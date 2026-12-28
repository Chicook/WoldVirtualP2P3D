"""Firma de artefactos y puerta PoP/ACL para operaciones de WorldStore.

La aplicación debe inyectar verificadores PoP y autoridades ACL reales. Este
módulo no convierte el HMAC interno de LucIA ni los tokens C# en PoP interoperable.
"""

from __future__ import annotations

import base64
import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from .world_store import SnapshotError, WorldStore


_SIGNATURE_FORMAT = "wvp-world-artifact-signature"
_SIGNATURE_SCHEMA = 1
_ALGORITHM = "ECDSA-P256-SHA256"
_MAX_MANIFEST_BYTES = 1_048_576
_MAX_SIGNED_SNAPSHOT_BYTES = 16 * 1024**3
_HASH_CHUNK_BYTES = 1024 * 1024


def nonce_is_valid(nonce: object) -> bool:
    """Contrato PoP: hex ASCII par, 128–512 bits; evita espacios y tamaños abusivos."""
    return (isinstance(nonce, str) and 32 <= len(nonce) <= 128 and len(nonce) % 2 == 0
            and all(char in "0123456789abcdefABCDEF" for char in nonce))


class WorldSecurityError(Exception):
    """Rechazo de autenticidad, PoP o autorización."""


class AuthorizationDenied(WorldSecurityError):
    """PoP/ACL ausente, inválido, expirado o denegado."""


class ArtifactSignatureError(WorldSecurityError):
    """Firma de manifiesto o snapshot ausente, alterada o no confiable."""


@dataclass(frozen=True)
class ProofOfPresence:
    subject: str
    audience: str
    expires_at: datetime
    nonce: str
    proof: bytes


class ProofVerifier(Protocol):
    def verify(self, proof: ProofOfPresence, *, now: datetime) -> bool: ...


class AclAuthorizer(Protocol):
    def authorize(self, subject: str, action: str, resource: str) -> bool: ...


class ReplayCache(Protocol):
    def consume(self, subject: str, nonce: str, expires_at: datetime, *, now: datetime) -> bool: ...


class InMemoryReplayCache:
    """Cache anti-replay local acotada; producción multi-nodo debe inyectar una compartida."""

    def __init__(self, *, max_entries: int = 100_000) -> None:
        if max_entries <= 0:
            raise ValueError("max_entries debe ser positivo")
        self._max_entries = max_entries
        self._entries: dict[str, datetime] = {}
        self._lock = threading.Lock()

    def consume(self, subject: str, nonce: str, expires_at: datetime, *, now: datetime) -> bool:
        key = f"{subject}:{nonce}"
        with self._lock:
            for existing, expiry in tuple(self._entries.items()):
                if expiry <= now:
                    del self._entries[existing]
            if key in self._entries or len(self._entries) >= self._max_entries:
                return False
            self._entries[key] = expires_at
            return True


def _canonical_json(value: Any) -> bytes:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    if len(encoded) > _MAX_MANIFEST_BYTES:
        raise ValueError("El manifiesto excede el límite firmado de 1 MiB")
    return encoded


def _sha256_file(path: Path) -> str:
    if path.stat().st_size > _MAX_SIGNED_SNAPSHOT_BYTES:
        raise SnapshotError("El snapshot excede el máximo firmado de 16 GiB")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(_HASH_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def _key_id(key: ec.EllipticCurvePublicKey) -> str:
    encoded = key.public_bytes(serialization.Encoding.DER,
                               serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(encoded).hexdigest()


class ArtifactSigner:
    """Firma ECDSA P-256 para manifiestos JSON y bytes exactos de snapshots.

    La confianza se ancla externamente: el verificador recibe un mapa explícito
    de key_id a clave pública confiable. No se aceptan claves del propio sobre.
    """

    def __init__(self, private_key: ec.EllipticCurvePrivateKey) -> None:
        if not isinstance(private_key, ec.EllipticCurvePrivateKey) or not isinstance(
            private_key.curve, ec.SECP256R1
        ):
            raise TypeError("Se requiere clave privada ECDSA P-256")
        self._private_key = private_key
        self.key_id = _key_id(private_key.public_key())

    @property
    def public_key(self) -> ec.EllipticCurvePublicKey:
        return self._private_key.public_key()

    @classmethod
    def cargar_pem(cls, path: Path | str, password: bytes | None = None) -> "ArtifactSigner":
        """Carga una clave ECDSA PEM provista por el despliegue (nunca genera una clave silenciosa)."""
        key_data = Path(path).read_bytes()
        key = serialization.load_pem_private_key(key_data, password=password)
        if not isinstance(key, ec.EllipticCurvePrivateKey):
            raise TypeError("El PEM no contiene una clave privada ECDSA")
        return cls(key)

    @classmethod
    def generar(cls) -> "ArtifactSigner":
        return cls(ec.generate_private_key(ec.SECP256R1()))

    def firmar_manifiesto(self, manifest: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(manifest, dict):
            raise TypeError("manifest debe ser un objeto JSON")
        return self._firmar("manifest", _canonical_json(manifest))

    @staticmethod
    def verificar_manifiesto(
        manifest: dict[str, Any], envelope: dict[str, Any], trusted_keys: dict[str, ec.EllipticCurvePublicKey]
    ) -> bool:
        if not isinstance(manifest, dict):
            raise ArtifactSignatureError("manifiesto inválido")
        return ArtifactSigner._verificar("manifest", _canonical_json(manifest), envelope, trusted_keys)

    def firmar_snapshot(self, snapshot: Path | str) -> dict[str, Any]:
        path = Path(snapshot)
        if not path.is_file():
            raise SnapshotError("No existe el archivo snapshot")
        return self._firmar_digest("snapshot", _sha256_file(path))

    @staticmethod
    def verificar_snapshot(
        snapshot: Path | str, envelope: dict[str, Any], trusted_keys: dict[str, ec.EllipticCurvePublicKey]
    ) -> bool:
        path = Path(snapshot)
        if not path.is_file():
            raise ArtifactSignatureError("No existe el snapshot firmado")
        return ArtifactSigner._verificar_digest("snapshot", _sha256_file(path), envelope, trusted_keys)

    def _firmar(self, purpose: str, payload: bytes) -> dict[str, Any]:
        return self._firmar_digest(purpose, hashlib.sha256(payload).hexdigest())

    def _firmar_digest(self, purpose: str, digest: str) -> dict[str, Any]:
        signed = {"format": _SIGNATURE_FORMAT, "schema_version": _SIGNATURE_SCHEMA,
                  "algorithm": _ALGORITHM, "purpose": purpose, "key_id": self.key_id,
                  "payload_sha256": digest}
        signature = self._private_key.sign(_canonical_json(signed), ec.ECDSA(hashes.SHA256()))
        return {**signed, "signature": base64.b64encode(signature).decode("ascii")}

    @staticmethod
    def _verificar(purpose: str, payload: bytes, envelope: dict[str, Any],
                   trusted_keys: dict[str, ec.EllipticCurvePublicKey]) -> bool:
        return ArtifactSigner._verificar_digest(
            purpose, hashlib.sha256(payload).hexdigest(), envelope, trusted_keys
        )

    @staticmethod
    def _verificar_digest(purpose: str, digest: str, envelope: dict[str, Any],
                          trusted_keys: dict[str, ec.EllipticCurvePublicKey]) -> bool:
        try:
            if not isinstance(envelope, dict) or set(envelope) != {
                "format", "schema_version", "algorithm", "purpose", "key_id", "payload_sha256", "signature"
            }:
                raise ValueError("sobre de firma incompleto o con campos inesperados")
            key_id = envelope["key_id"]
            key = trusted_keys.get(key_id) if isinstance(trusted_keys, dict) else None
            if (envelope["format"] != _SIGNATURE_FORMAT or envelope["schema_version"] != _SIGNATURE_SCHEMA
                    or envelope["algorithm"] != _ALGORITHM or envelope["purpose"] != purpose
                    or not isinstance(key, ec.EllipticCurvePublicKey)
                    or not isinstance(key.curve, ec.SECP256R1) or _key_id(key) != key_id
                    or envelope["payload_sha256"] != digest):
                raise ValueError("sobre incompatible, payload alterado o clave no confiable")
            signature = base64.b64decode(envelope["signature"], validate=True)
            signed = {name: envelope[name] for name in (
                "format", "schema_version", "algorithm", "purpose", "key_id", "payload_sha256"
            )}
            key.verify(signature, _canonical_json(signed), ec.ECDSA(hashes.SHA256()))
            return True
        except (InvalidSignature, ValueError, TypeError, KeyError, base64.binascii.Error) as exc:
            raise ArtifactSignatureError("Firma de artefacto inválida") from exc


class WorldStoreGuard:
    """Puerta obligatoria para persistencia/restauración con denegación por defecto."""

    def __init__(self, store: WorldStore, *, audience: str,
                 proof_verifier: ProofVerifier | None, acl: AclAuthorizer | None,
                 replay_cache: ReplayCache | None = None) -> None:
        self._store = store
        self._audience = audience
        self._proof_verifier = proof_verifier
        self._acl = acl
        self._replay_cache = replay_cache or InMemoryReplayCache()

    def guardar_asset(self, proof: ProofOfPresence | None, content: bytes) -> str:
        digest = hashlib.sha256(content).hexdigest()
        self._authorize(proof, "world.asset.write", f"asset:{digest}")
        return self._store.guardar_asset(content)

    def aplicar_delta(self, proof: ProofOfPresence | None, delta: dict[str, Any]) -> bool:
        island = delta.get("island_id") if isinstance(delta, dict) else ""
        self._authorize(proof, "world.delta.write", f"island:{island}")
        return self._store.aplicar_delta(delta)

    def crear_snapshot(self, proof: ProofOfPresence | None, destino: Path | str) -> str:
        self._authorize(proof, "world.snapshot.create", f"destination:{Path(destino).resolve()}")
        return self._store.crear_snapshot(destino)

    def restaurar_snapshot(
        self, proof: ProofOfPresence | None, snapshot: Path | str, destino: Path | str,
        envelope: dict[str, Any], trusted_keys: dict[str, ec.EllipticCurvePublicKey], **limits: Any,
    ) -> WorldStore:
        self._authorize(proof, "world.snapshot.restore", f"destination:{Path(destino).resolve()}")
        ArtifactSigner.verificar_snapshot(snapshot, envelope, trusted_keys)
        return WorldStore.restaurar_snapshot(snapshot, destino, **limits)

    def _authorize(self, proof: ProofOfPresence | None, action: str, resource: str) -> None:
        now = datetime.now(timezone.utc)
        if (not isinstance(proof, ProofOfPresence) or self._proof_verifier is None or self._acl is None
                or not isinstance(proof.subject, str) or not proof.subject.strip()
                or proof.audience != self._audience or not nonce_is_valid(proof.nonce)
                or not isinstance(proof.proof, bytes) or not proof.proof
                or not isinstance(proof.expires_at, datetime) or proof.expires_at.tzinfo is None
                or proof.expires_at <= now):
            raise AuthorizationDenied("PoP ausente, mal formado, expirado o con audiencia incorrecta")
        try:
            if self._proof_verifier.verify(proof, now=now) is not True:
                raise AuthorizationDenied("ProofOfPresence inválido")
            if not self._replay_cache.consume(proof.subject, proof.nonce, proof.expires_at, now=now):
                raise AuthorizationDenied("Nonce PoP repetido o cache anti-replay saturada")
            if self._acl.authorize(proof.subject, action, resource) is not True:
                raise AuthorizationDenied("ACL denegó la operación")
        except AuthorizationDenied:
            raise
        except Exception as exc:
            raise AuthorizationDenied("Fallo de PoP/ACL; operación denegada") from exc
