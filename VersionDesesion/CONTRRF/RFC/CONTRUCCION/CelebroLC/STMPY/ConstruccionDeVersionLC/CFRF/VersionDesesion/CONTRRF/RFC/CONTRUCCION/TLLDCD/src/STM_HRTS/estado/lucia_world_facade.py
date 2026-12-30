"""Fachada protegida de almacenamiento para LucIA.

La construcción requiere adaptadores PoP/ACL productivos y claves explícitas.
Sin ellos no se ofrece fallback ni se habilita el acceso directo al store.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec

from .world_security import (
    ArtifactSignatureError,
    ArtifactSigner,
    ProofOfPresence,
    ProofVerifier,
    AclAuthorizer,
    WorldStoreGuard,
)
from .world_store import ManifestError, WorldStore, WorldStoreError


_MAX_SIGNATURE_FILE = 16_384


class LucIAWorldFacade:
    """API de LucIA para escribir/restaurar WorldStore con autorización y firma persistida."""

    def __init__(
        self,
        store: WorldStore,
        *,
        audience: str,
        proof_verifier: ProofVerifier,
        acl: AclAuthorizer,
        signer: ArtifactSigner,
        trusted_keys: dict[str, ec.EllipticCurvePublicKey],
    ) -> None:
        if not audience or proof_verifier is None or acl is None or signer is None:
            raise ValueError("La fachada requiere audiencia, verificador PoP, ACL y clave firmante")
        if not isinstance(trusted_keys, dict) or signer.key_id not in trusted_keys:
            raise ValueError("La clave firmante debe pertenecer al conjunto de claves confiables")
        trusted_signer = trusted_keys[signer.key_id]
        if (not isinstance(trusted_signer, ec.EllipticCurvePublicKey)
                or trusted_signer.public_numbers() != signer.public_key.public_numbers()):
            raise ValueError("La clave pública confiable del firmante es inválida")
        self._store = store
        self._signer = signer
        self._trusted_keys = dict(trusted_keys)
        self._guard = WorldStoreGuard(
            store, audience=audience, proof_verifier=proof_verifier, acl=acl
        )

    def guardar_asset(self, proof: ProofOfPresence, content: bytes) -> str:
        self._verificar_estado_firmado_si_existe()
        digest = self._guard.guardar_asset(proof, content)
        self._firmar_manifest_actual()
        return digest

    def aplicar_delta(self, proof: ProofOfPresence, delta: dict[str, Any]) -> bool:
        self._verificar_estado_firmado_si_existe()
        applied = self._guard.aplicar_delta(proof, delta)
        if applied:
            self._firmar_manifest_actual()
        return applied

    def crear_snapshot(self, proof: ProofOfPresence, destino: Path | str) -> str:
        self._verificar_estado_firmado_si_existe()
        path = Path(destino).expanduser().resolve()
        digest = self._guard.crear_snapshot(proof, path)
        try:
            self._firmar_manifest_actual()
            envelope = self._signer.firmar_snapshot(path)
            self._guardar_json_atomico(self._signature_path(path), envelope)
            ArtifactSigner.verificar_snapshot(path, self._leer_json(self._signature_path(path)), self._trusted_keys)
        except Exception:
            # El archivo lo creó esta llamada y todavía no se entrega como snapshot válido.
            path.unlink(missing_ok=True)
            self._signature_path(path).unlink(missing_ok=True)
            raise
        return digest

    def restaurar_snapshot(
        self, proof: ProofOfPresence, snapshot: Path | str, destino: Path | str,
    ) -> WorldStore:
        path = Path(snapshot).expanduser().resolve()
        envelope = self._leer_json(self._signature_path(path))
        restored = self._guard.restaurar_snapshot(
            proof, path, destino, envelope, self._trusted_keys
        )
        try:
            self._firmar_manifest(restored)
        except Exception:
            # WorldStore solo publica en destino nuevo; si no se puede sellar, no dejar estado usable.
            import shutil
            shutil.rmtree(restored.root.parent.parent, ignore_errors=True)
            raise
        return restored

    def verificar_manifest_firmado(self) -> bool:
        manifest_path = self._store.root / "manifest.json"
        envelope_path = self._manifest_signature_path()
        manifest = self._leer_json(manifest_path)
        envelope = self._leer_json(envelope_path)
        ArtifactSigner.verificar_manifiesto(manifest, envelope, self._trusted_keys)
        report = self._store.verificar_manifest()
        if not report["valido"]:
            raise ManifestError("Manifiesto/almacén inválido: " + "; ".join(report["errores"]))
        return True

    def _verificar_estado_firmado_si_existe(self) -> None:
        if not self._store.root.exists():
            return
        manifest = self._store.root / "manifest.json"
        if manifest.exists():
            self.verificar_manifest_firmado()
            return
        if any(self._store.root.iterdir()):
            raise ArtifactSignatureError("Hay datos en el almacén sin manifiesto firmado")

    def _firmar_manifest_actual(self) -> None:
        self._firmar_manifest(self._store)

    def _firmar_manifest(self, store: WorldStore) -> None:
        manifest = store.crear_manifest()
        envelope = self._signer.firmar_manifiesto(manifest)
        path = store.root / "manifest.json.sig.json"
        self._guardar_json_atomico(path, envelope)
        ArtifactSigner.verificar_manifiesto(manifest, self._leer_json(path), self._trusted_keys)

    def _manifest_signature_path(self) -> Path:
        return self._store.root / "manifest.json.sig.json"

    @staticmethod
    def _signature_path(snapshot: Path) -> Path:
        return snapshot.with_name(snapshot.name + ".sig.json")

    @staticmethod
    def _leer_json(path: Path) -> dict[str, Any]:
        try:
            if not path.is_file() or path.stat().st_size > _MAX_SIGNATURE_FILE:
                raise ArtifactSignatureError("Sobre de firma ausente o excede el límite")
            value = json.loads(
                path.read_text(encoding="utf-8"),
                object_pairs_hook=LucIAWorldFacade._json_sin_duplicados,
            )
            if not isinstance(value, dict):
                raise ArtifactSignatureError("El artefacto firmado debe ser un objeto JSON")
            return value
        except ArtifactSignatureError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            raise ArtifactSignatureError("No se pudo leer el artefacto firmado") from exc

    @staticmethod
    def _json_sin_duplicados(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("clave JSON duplicada")
            result[key] = value
        return result

    @staticmethod
    def _guardar_json_atomico(path: Path, value: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if len(data) > _MAX_SIGNATURE_FILE:
            raise ArtifactSignatureError("Sobre de firma excede el límite de almacenamiento")
        fd, temp_name = tempfile.mkstemp(prefix=".signature-", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, path)
        except Exception:
            Path(temp_name).unlink(missing_ok=True)
            raise
