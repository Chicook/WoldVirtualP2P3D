"""Primitivas locales para blobs direccionados por contenido y deltas idempotentes.

Este módulo no autentica pares ni decide permisos. El servicio que lo invoque debe
validar firma, identidad, ACL, epoch y protocolo antes de persistir un delta.
Cada raíz debe tener un único escritor activo; la coordinación entre procesos y
la réplica de red se implementan en capas superiores.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import threading
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any, Iterator


_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_PAYLOAD = 1_048_576  # 1 MiB, límite local provisional por delta NDJSON, no contrato de red.
MAX_SNAPSHOT_BYTES = 16 * 1024**3  # techo local de expansión ZIP, configurable al restaurar.
_MANIFEST_FORMAT = "wvp-world-cache-manifest"
_MANIFEST_SCHEMA_VERSION = 1
_SNAPSHOT_FORMAT = "wvp-world-cache-snapshot"
_SNAPSHOT_SCHEMA_VERSION = 1
_SNAPSHOT_PREFIX = "world-cache/v1/"


class WorldStoreError(Exception):
    """Error base de almacenamiento del mundo."""


class DeltaConflictError(WorldStoreError):
    """El delta repite identidad con otro contenido o rompe su secuencia."""


class CorruptJournalError(WorldStoreError):
    """El journal local está incompleto o contiene una entrada inválida."""


class ManifestError(WorldStoreError):
    """El manifiesto falta, está corrupto o discrepa del estado persistido."""


class SnapshotError(WorldStoreError):
    """Snapshot incompleto, corrupto, inválido o fuera de los límites."""


class SequenceGapError(DeltaConflictError):
    """Falta una secuencia previa; el llamador debe solicitar/reconciliar el hueco."""


class WorldStore:
    """Guarda assets inmutables y un journal NDJSON por isla bajo ``world-cache/v1``.

    ``MAX_PAYLOAD`` es un guard local provisional de 1 MiB por línea/delta,
    elegido para acotar parseo y journal local. No es todavía un límite de
    transporte: el contrato de red debe ratificarse aparte antes de interop.
    Cada raíz requiere un único escritor activo. Este módulo no resuelve conflictos
    semánticos entre orígenes ni autentica/autoriza al emisor.
    """

    def __init__(self, root: Path | str, *, max_payload_bytes: int = MAX_PAYLOAD) -> None:
        if isinstance(max_payload_bytes, bool) or not isinstance(max_payload_bytes, int) or max_payload_bytes <= 0:
            raise ValueError("max_payload_bytes debe ser un entero positivo")
        self.root = Path(root).expanduser().resolve() / "world-cache" / "v1"
        self.max_payload_bytes = int(max_payload_bytes)
        self._lock = threading.RLock()

    def guardar_asset(self, contenido: bytes | bytearray | memoryview) -> str:
        """Persiste un blob por SHA-256 y devuelve su digest hexadecimal."""
        if not isinstance(contenido, (bytes, bytearray, memoryview)):
            raise TypeError("contenido debe ser bytes")
        blob = bytes(contenido)
        digest = hashlib.sha256(blob).hexdigest()
        destino = self._path("assets", "sha256", digest[:2], digest)

        with self._lock:
            self._validar_estado_previo()
            destino.parent.mkdir(parents=True, exist_ok=True)
            self._assert_inside_root(destino)
            if destino.exists():
                if not destino.is_file() or hashlib.sha256(destino.read_bytes()).hexdigest() != digest:
                    raise WorldStoreError("El blob existente no coincide con su SHA-256")
                return digest
            self._atomic_write(destino, blob)
            self._guardar_manifest()
        return digest

    def aplicar_delta(self, delta: dict[str, Any]) -> bool:
        """Añade un delta validado por el llamador; False significa duplicado idéntico.

        Se exige secuencia contigua por ``origin_node_id`` dentro de cada isla.
        Deltas fuera de orden deben retenerse/reconciliarse en la capa de red.
        """
        if not isinstance(delta, dict):
            raise TypeError("delta debe ser un objeto JSON")

        delta_id = self._validar_id(delta.get("delta_id"), "delta_id")
        island_id = self._validar_id(delta.get("island_id"), "island_id")
        origin_id = self._validar_id(delta.get("origin_node_id"), "origin_node_id")
        sequence = delta.get("sequence")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            raise ValueError("sequence debe ser un entero positivo")
        if not isinstance(delta.get("operation"), dict):
            raise ValueError("operation debe ser un objeto")

        asset_hashes = delta.get("asset_hashes", [])
        if not isinstance(asset_hashes, list) or any(
            not isinstance(value, str) or not _SHA256_RE.fullmatch(value)
            for value in asset_hashes
        ):
            raise ValueError("asset_hashes debe contener SHA-256 hexadecimales")

        encoded = self._encode_json(delta)
        line = encoded + b"\n"
        if len(line) > self.max_payload_bytes:
            raise ValueError(
                f"delta excede max_payload_bytes ({len(line)} > {self.max_payload_bytes})"
            )

        journal = self._path("events", f"{island_id}.ndjson")
        with self._lock:
            self._validar_estado_previo()
            for digest in asset_hashes:
                blob_path = self._path("assets", "sha256", digest[:2], digest)
                if not blob_path.is_file() or hashlib.sha256(blob_path.read_bytes()).hexdigest() != digest:
                    raise WorldStoreError(f"Asset ausente o corrupto: {digest}")

            entries = self._leer_journal(journal)
            highest_by_origin: dict[str, int] = {}
            for existing in entries:
                existing_id = existing.get("delta_id")
                existing_origin = existing.get("origin_node_id")
                existing_sequence = existing.get("sequence")
                if not isinstance(existing_id, str) or not isinstance(existing_origin, str):
                    raise CorruptJournalError("Entrada de journal sin identidad de delta/origen")
                if isinstance(existing_sequence, bool) or not isinstance(existing_sequence, int):
                    raise CorruptJournalError("Secuencia inválida en journal")
                highest_by_origin[existing_origin] = max(
                    highest_by_origin.get(existing_origin, 0), existing_sequence
                )
                if existing_id == delta_id:
                    if self._encode_json(existing) == encoded:
                        return False
                    raise DeltaConflictError("delta_id ya existe con contenido distinto")

            expected = highest_by_origin.get(origin_id, 0) + 1
            if sequence > expected:
                raise SequenceGapError(
                    f"Falta secuencia para {origin_id}: esperada {expected}, recibida {sequence}"
                )
            if sequence < expected:
                raise DeltaConflictError(
                    f"Conflicto de secuencia para {origin_id}: siguiente {expected}, recibida {sequence}"
                )

            previous = journal.read_bytes() if journal.exists() else b""
            self._assert_inside_root(journal)
            if previous and not previous.endswith(b"\n"):
                raise CorruptJournalError("El journal termina en una línea parcial")
            self._atomic_write(journal, previous + line)
            self._guardar_manifest()
        return True

    def secuencia_esperada(self, island_id: str, origin_node_id: str) -> int:
        """Devuelve la próxima secuencia requerida para solicitar/reconciliar un hueco."""
        island = self._validar_id(island_id, "island_id")
        origin = self._validar_id(origin_node_id, "origin_node_id")
        journal = self._path("events", f"{island}.ndjson")
        with self._lock:
            self._validar_estado_previo()
            entries = self._leer_journal(journal)
            highest = max(
                (entry.get("sequence", 0) for entry in entries if entry.get("origin_node_id") == origin),
                default=0,
            )
            return highest + 1

    def iterar_deltas(self, island_id: str) -> Iterator[dict[str, Any]]:
        island = self._validar_id(island_id, "island_id")
        journal = self._path("events", f"{island}.ndjson")
        with self._lock:
            self._validar_estado_previo()
            entries = self._leer_journal(journal)
        yield from entries

    def ruta_asset(self, digest: str) -> Path:
        if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
            raise ValueError("digest debe ser SHA-256 hexadecimal")
        return self._path("assets", "sha256", digest[:2], digest)

    def crear_manifest(self) -> dict[str, Any]:
        """Crea el manifiesto inicial; rechaza reemplazar estado existente sin manifiesto."""
        with self._lock:
            if self._manifest_path().exists():
                self._validar_estado_previo()
                return self._leer_manifest()
            estado = self._escanear_estado()
            if estado["assets"] or estado["islands"]:
                raise ManifestError("Hay datos sin manifiesto; usar reconstruir_manifest(confirmar=True)")
            return self._guardar_manifest()

    def reconstruir_manifest(self, *, confirmar: bool = False) -> dict[str, Any]:
        """Reconstruye metadatos desde journals/assets verificados tras confirmación explícita."""
        if not confirmar:
            raise ManifestError("La reconstrucción requiere confirmar=True después de auditar los datos")
        with self._lock:
            actual = self._escanear_estado()
            return self._guardar_manifest(estado=actual, permitir_manifest_invalido=True)

    def verificar_manifest(self) -> dict[str, Any]:
        """Verifica integridad propia y correspondencia del manifiesto con los archivos."""
        with self._lock:
            try:
                manifest = self._leer_manifest()
                estado = self._escanear_estado()
                valido = self._estado_manifest(manifest) == estado
                return {"valido": valido, "errores": [] if valido else ["El manifiesto discrepa del almacén"]}
            except (OSError, WorldStoreError, ValueError, KeyError) as exc:
                return {"valido": False, "errores": [str(exc)]}

    def crear_snapshot(self, destino: Path | str) -> str:
        """Crea ZIP verificable fuera del almacén; no reemplaza snapshots existentes.

        Devuelve SHA-256 del archivo creado. El digest detecta corrupción accidental,
        pero no autentica el origen: la capa externa ``world_security`` firma/verifica
        el snapshot antes de restaurarlo bajo su puerta PoP/ACL.
        """
        destino = Path(destino).expanduser().resolve()
        if destino == self.root or destino.is_relative_to(self.root):
            raise SnapshotError("El snapshot debe guardarse fuera de world-cache/v1")
        destino.parent.mkdir(parents=True, exist_ok=True)

        with self._lock:
            self._asegurar_manifest()
            verificacion = self.verificar_manifest()
            if not verificacion["valido"]:
                raise ManifestError("No se crea snapshot desde almacén no verificado")
            archivos = self._archivos_snapshot()
            descriptor = {
                "format": _SNAPSHOT_FORMAT,
                "schema_version": _SNAPSHOT_SCHEMA_VERSION,
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "files": {
                    f"{_SNAPSHOT_PREFIX}{rel.as_posix()}": {
                        "sha256": self._sha256_archivo(path),
                        "size": path.stat().st_size,
                    }
                    for rel, path in archivos
                },
            }
            descriptor_bytes = self._encode_json(descriptor)
            fd, temp_name = tempfile.mkstemp(prefix=".snapshot-", suffix=".tmp", dir=destino.parent)
            os.close(fd)
            temporal = Path(temp_name)
            try:
                with zipfile.ZipFile(temporal, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("snapshot.json", descriptor_bytes)
                    for rel, path in archivos:
                        archive.write(path, f"{_SNAPSHOT_PREFIX}{rel.as_posix()}")
                self._validar_archivo_snapshot(temporal, self.max_payload_bytes, MAX_SNAPSHOT_BYTES)
                # Windows rename is atomic within this directory and refuses overwrite.
                # POSIX uses hard-link publication because link() is no-clobber atomic.
                if os.name == "nt":
                    os.rename(temporal, destino)
                else:
                    os.link(temporal, destino)
                    temporal.unlink()
            except FileExistsError:
                temporal.unlink(missing_ok=True)
                raise
            except Exception:
                temporal.unlink(missing_ok=True)
                raise
        return self._sha256_archivo(destino)

    @classmethod
    def restaurar_snapshot(
        cls,
        snapshot: Path | str,
        destino: Path | str,
        *,
        max_payload_bytes: int = MAX_PAYLOAD,
        max_snapshot_bytes: int = MAX_SNAPSHOT_BYTES,
    ) -> "WorldStore":
        """Restaura a un destino nuevo, validado y aislado; nunca sobrescribe uno existente.

        La extracción se prepara en un directorio hermano del destino, se verifica
        íntegramente y se publica mediante rename en el mismo volumen. Si falla la
        lectura, validación o publicación, se elimina el staging y el destino previo
        (si lo hubiera) queda intacto.
