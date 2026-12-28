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
        """
        snapshot_path = Path(snapshot).expanduser().resolve()
        destino_path = Path(destino).expanduser().resolve()
        if not snapshot_path.is_file():
            raise SnapshotError("No existe el archivo snapshot")
        if destino_path.exists():
            raise FileExistsError(f"El destino de restauración ya existe: {destino_path}")
        destino_path.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=f".{destino_path.name}.restore-", dir=destino_path.parent))
        try:
            cls._validar_archivo_snapshot(snapshot_path, max_payload_bytes, max_snapshot_bytes)
            cls._extraer_snapshot(
                snapshot_path, staging, max_payload_bytes, max_snapshot_bytes
            )
            restored = cls(staging, max_payload_bytes=max_payload_bytes)
            result = restored.verificar_manifest()
            if not result["valido"]:
                raise SnapshotError("El manifiesto restaurado no valida: " + "; ".join(result["errores"]))
            if destino_path.exists():
                raise FileExistsError(f"El destino de restauración apareció durante la operación: {destino_path}")
            os.rename(staging, destino_path)
            return cls(destino_path, max_payload_bytes=max_payload_bytes)
        except Exception:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
            raise

    def _manifest_path(self) -> Path:
        return self._path("manifest.json")

    def _validar_estado_previo(self) -> None:
        manifest_path = self._manifest_path()
        if not manifest_path.exists():
            estado = self._escanear_estado()
            if estado["assets"] or estado["islands"]:
                raise ManifestError("El almacén tiene datos pero carece de manifiesto íntegro")
            return
        manifest = self._leer_manifest()
        if self._estado_manifest(manifest) != self._escanear_estado():
            raise ManifestError("El manifiesto no coincide con los datos persistidos")

    def _asegurar_manifest(self) -> None:
        if not self._manifest_path().exists():
            estado = self._escanear_estado()
            if estado["assets"] or estado["islands"]:
                raise ManifestError("No se crea snapshot de datos sin manifiesto")
            self._guardar_manifest(estado=estado)

    def _guardar_manifest(
        self,
        *,
        estado: dict[str, Any] | None = None,
        permitir_manifest_invalido: bool = False,
    ) -> dict[str, Any]:
        ruta = self._manifest_path()
        generation = 0
        if ruta.exists():
            try:
                generation = self._leer_manifest()["generation"]
            except (OSError, ValueError, KeyError, ManifestError):
                if not permitir_manifest_invalido:
                    raise
        estado = estado if estado is not None else self._escanear_estado()
        manifest: dict[str, Any] = {
            "format": _MANIFEST_FORMAT,
            "schema_version": _MANIFEST_SCHEMA_VERSION,
            "generation": generation + 1,
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            **estado,
        }
        manifest["integrity_sha256"] = hashlib.sha256(self._encode_json(manifest)).hexdigest()
        self._atomic_write(ruta, self._encode_json(manifest))
        return manifest

    def _leer_manifest(self) -> dict[str, Any]:
        ruta = self._manifest_path()
        if not ruta.is_file():
            raise ManifestError("manifest.json ausente")
        try:
            parsed = json.loads(ruta.read_bytes(), object_pairs_hook=self._sin_claves_duplicadas)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise ManifestError("manifest.json no es JSON válido") from exc
        if not isinstance(parsed, dict):
            raise ManifestError("manifest.json debe ser un objeto")
        integrity = parsed.get("integrity_sha256")
        unsigned = {key: value for key, value in parsed.items() if key != "integrity_sha256"}
        if (
            parsed.get("format") != _MANIFEST_FORMAT
            or parsed.get("schema_version") != _MANIFEST_SCHEMA_VERSION
            or isinstance(parsed.get("generation"), bool)
            or not isinstance(parsed.get("generation"), int)
            or parsed["generation"] < 1
            or not isinstance(integrity, str)
            or hashlib.sha256(self._encode_json(unsigned)).hexdigest() != integrity
        ):
            raise ManifestError("Formato, generación o hash de integridad del manifiesto inválido")
        return parsed

    def _escanear_estado(self) -> dict[str, Any]:
        assets_dir = self._path("assets", "sha256")
        events_dir = self._path("events")
        if assets_dir.is_symlink() or events_dir.is_symlink():
            raise WorldStoreError("No se permiten directorios de caché simbólicos")
        assets: dict[str, int] = {}
        if assets_dir.exists():
            for path in assets_dir.rglob("*"):
                self._assert_inside_root(path)
                if path.is_symlink():
                    raise WorldStoreError(f"Enlace simbólico no permitido en caché: {path}")
                if path.is_dir():
                    continue
                digest = path.name
                relative_parts = path.relative_to(assets_dir).parts
                if (
                    not path.is_file()
                    or path.is_symlink()
                    or len(relative_parts) != 2
                    or not _SHA256_RE.fullmatch(digest)
                    or path.parent.name != digest[:2]
                    or self._sha256_archivo(path) != digest
                ):
                    raise WorldStoreError(f"Blob inválido o corrupto en caché: {path}")
                assets[digest] = path.stat().st_size

        islands: dict[str, Any] = {}
        if events_dir.exists():
            journals = list(events_dir.iterdir())
            if any(path.is_symlink() or not path.is_file() or path.suffix != ".ndjson" for path in journals):
                raise CorruptJournalError("El directorio events contiene entradas no admitidas")
            for journal in sorted(journals):
                self._assert_inside_root(journal)
                island_id = self._validar_id(journal.stem, "island_id")
                entries = self._leer_journal(journal)
                heads: dict[str, int] = {}
                seen_ids: set[str] = set()
                refs: set[str] = set()
                for entry in entries:
                    if entry.get("island_id") != island_id:
                        raise CorruptJournalError(f"Delta de otra isla en {journal.name}")
                    delta_id = self._validar_id(entry.get("delta_id"), "delta_id")
                    origin = self._validar_id(entry.get("origin_node_id"), "origin_node_id")
                    seq = entry.get("sequence")
                    if (
                        isinstance(seq, bool)
                        or not isinstance(seq, int)
                        or seq < 1
                        or seq != heads.get(origin, 0) + 1
                    ):
                        raise CorruptJournalError(f"Secuencia inválida/no contigua en {journal.name}")
                    if delta_id in seen_ids:
                        raise CorruptJournalError(f"delta_id duplicado en {journal.name}: {delta_id}")
                    if not isinstance(entry.get("operation"), dict):
                        raise CorruptJournalError(f"Operación inválida en {journal.name}")
                    hashes = entry.get("asset_hashes", [])
                    if not isinstance(hashes, list):
                        raise CorruptJournalError(f"asset_hashes inválido en {journal.name}")
                    for digest in hashes:
                        if not isinstance(digest, str) or digest not in assets:
                            raise CorruptJournalError(f"Asset no verificado en {journal.name}")
                        refs.add(digest)
                    heads[origin] = seq
                    seen_ids.add(delta_id)
                journal_bytes = journal.read_bytes()
                for line in journal_bytes.splitlines(keepends=True):
                    if len(line) > self.max_payload_bytes:
                        raise CorruptJournalError(f"Delta supera MAX_PAYLOAD en {journal.name}")
                islands[island_id] = {
                    "event_count": len(entries),
                    "journal_sha256": hashlib.sha256(journal_bytes).hexdigest(),
                    "heads_by_origin": dict(sorted(heads.items())),
                    "asset_hashes": sorted(refs),
                }
        return {"assets": dict(sorted(assets.items())), "islands": islands}

    @staticmethod
    def _estado_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
        return {"assets": manifest.get("assets"), "islands": manifest.get("islands")}

    def _archivos_snapshot(self) -> list[tuple[Path, Path]]:
        paths = [self._manifest_path()]
        for directory in (self._path("events"), self._path("assets")):
            if directory.exists():
                paths.extend(path for path in directory.rglob("*") if path.is_file())
        result: list[tuple[Path, Path]] = []
        for path in sorted(paths):
            self._assert_inside_root(path)
            if path.is_symlink():
                raise SnapshotError(f"No se archivan enlaces simbólicos: {path}")
            result.append((path.relative_to(self.root), path))
        return result

    @classmethod
    def _validar_archivo_snapshot(
        cls, path: Path, max_payload_bytes: int, max_snapshot_bytes: int
    ) -> dict[str, Any]:
        if (
            isinstance(max_payload_bytes, bool)
            or not isinstance(max_payload_bytes, int)
            or max_payload_bytes <= 0
            or isinstance(max_snapshot_bytes, bool)
            or not isinstance(max_snapshot_bytes, int)
            or max_snapshot_bytes <= 0
        ):
            raise ValueError("Los límites de payload y snapshot deben ser positivos")
        try:
            with zipfile.ZipFile(path, "r") as archive:
                infos = archive.infolist()
                names = [item.filename for item in infos]
                if len(infos) > 100_000 or len(names) != len(set(names)):
                    raise SnapshotError("Snapshot con demasiadas entradas o nombres duplicados")
                by_name = {item.filename: item for item in infos}
                if "snapshot.json" not in by_name:
                    raise SnapshotError("Falta snapshot.json")
                descriptor_info = by_name["snapshot.json"]
                if descriptor_info.file_size > 4 * 1024 * 1024:
                    raise SnapshotError("Descriptor de snapshot demasiado grande")
                descriptor = json.loads(
                    archive.read(descriptor_info),
                    object_pairs_hook=cls._sin_claves_duplicadas,
                    parse_constant=cls._rechazar_constante_json,
                )
                if (
                    not isinstance(descriptor, dict)
                    or descriptor.get("format") != _SNAPSHOT_FORMAT
                    or descriptor.get("schema_version") != _SNAPSHOT_SCHEMA_VERSION
                    or not isinstance(descriptor.get("files"), dict)
                ):
                    raise SnapshotError("Descriptor de snapshot inválido")
                files = descriptor["files"]
                if set(files) != set(names) - {"snapshot.json"}:
                    raise SnapshotError("El snapshot está incompleto o contiene archivos no declarados")
                total = 0
                for name, metadata in files.items():
                    info = by_name[name]
                    cls._validar_nombre_snapshot(name)
                    mode = (info.external_attr >> 16) & 0o170000
                    if info.is_dir() or mode == stat.S_IFLNK or info.flag_bits & 0x1:
                        raise SnapshotError(f"Entrada no permitida: {name}")
                    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                        raise SnapshotError(f"Método de compresión no admitido: {name}")
                    if (
                        not isinstance(metadata, dict)
                        or isinstance(metadata.get("size"), bool)
                        or not isinstance(metadata.get("size"), int)
                        or metadata["size"] != info.file_size
                        or metadata["size"] < 0
                        or not isinstance(metadata.get("sha256"), str)
                        or not _SHA256_RE.fullmatch(metadata["sha256"])
                    ):
                        raise SnapshotError(f"Metadatos inválidos: {name}")
                    total += info.file_size
                    if total > max_snapshot_bytes:
                        raise SnapshotError("El snapshot supera max_snapshot_bytes")
                if f"{_SNAPSHOT_PREFIX}manifest.json" not in files:
                    raise SnapshotError("El snapshot no contiene manifiesto")
                return descriptor
        except SnapshotError:
            raise
        except (OSError, zipfile.BadZipFile, RuntimeError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise SnapshotError("No se pudo validar el contenedor snapshot") from exc

    @staticmethod
    def _validar_nombre_snapshot(name: str) -> None:
        if "\\" in name or name.startswith("/") or ".." in PurePosixPath(name).parts:
            raise SnapshotError(f"Ruta inválida en snapshot: {name}")
        if not name.startswith(_SNAPSHOT_PREFIX):
            raise SnapshotError(f"Ruta fuera del almacén en snapshot: {name}")
        relative = PurePosixPath(name[len(_SNAPSHOT_PREFIX):])
        parts = relative.parts
        if relative.as_posix() == "manifest.json":
            return
        if len(parts) == 2 and parts[0] == "events" and parts[1].endswith(".ndjson"):
            if _ID_RE.fullmatch(parts[1][:-7]):
                return
        if (
            len(parts) == 4
            and parts[:2] == ("assets", "sha256")
            and parts[2] == parts[3][:2]
            and _SHA256_RE.fullmatch(parts[3])
        ):
            return
        raise SnapshotError(f"Ruta/estructura no admitida en snapshot: {name}")

    @classmethod
    def _extraer_snapshot(
        cls, snapshot: Path, staging: Path, max_payload_bytes: int, max_snapshot_bytes: int
    ) -> None:
        with zipfile.ZipFile(snapshot, "r") as archive:
            descriptor = cls._validar_archivo_snapshot(
                snapshot, max_payload_bytes, max_snapshot_bytes
            )
            files = descriptor["files"]
            for name, metadata in files.items():
                info = archive.getinfo(name)
                relative = PurePosixPath(name)
                target = staging.joinpath(*relative.parts)
                resolved = target.resolve()
                if resolved != staging.resolve() and not resolved.is_relative_to(staging.resolve()):
                    raise SnapshotError("Extracción fuera del staging")
                target.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                copied = 0
                with archive.open(info, "r") as source, target.open("xb") as output:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        copied += len(chunk)
                        if copied > metadata["size"] or copied > max_snapshot_bytes:
                            raise SnapshotError(f"Tamaño real supera metadatos: {name}")
                        output.write(chunk)
                        digest.update(chunk)
                    output.flush()
                    os.fsync(output.fileno())
                if copied != metadata["size"] or digest.hexdigest() != metadata["sha256"]:
                    raise SnapshotError(f"Hash o tamaño inválido: {name}")

    @staticmethod
    def _sha256_archivo(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    def _leer_journal(self, path: Path) -> list[dict[str, Any]]:
        self._assert_inside_root(path)
        if not path.exists():
            return []
        if not path.is_file():
            raise CorruptJournalError("La ruta del journal no es un archivo regular")
        raw = path.read_bytes()
        if not raw.endswith(b"\n"):
            raise CorruptJournalError("El journal termina en una línea parcial")

        entries: list[dict[str, Any]] = []
        for numero, line in enumerate(raw.splitlines(), start=1):
            try:
                parsed = json.loads(
                    line,
                    object_pairs_hook=self._sin_claves_duplicadas,
                    parse_constant=self._rechazar_constante_json,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise CorruptJournalError(f"Journal inválido en línea {numero}") from exc
            if not isinstance(parsed, dict):
                raise CorruptJournalError(f"La línea {numero} no contiene un objeto JSON")
            entries.append(parsed)
        return entries

    @staticmethod
    def _sin_claves_duplicadas(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Clave JSON duplicada: {key}")
            result[key] = value
        return result

    @staticmethod
    def _rechazar_constante_json(value: str) -> None:
        raise ValueError(f"Constante JSON no estándar: {value}")

    @staticmethod
    def _encode_json(value: dict[str, Any]) -> bytes:
        try:
            return json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("delta no es JSON finito y serializable") from exc

    @staticmethod
    def _validar_id(value: Any, nombre: str) -> str:
        if not isinstance(value, str) or not _ID_RE.fullmatch(value):
            raise ValueError(f"{nombre} inválido")
        return value

    def _path(self, *parts: str) -> Path:
        path = self.root.joinpath(*parts)
        self._assert_inside_root(path)
        return path

    def _assert_inside_root(self, path: Path) -> None:
        resolved = path.resolve()
        if resolved != self.root and not resolved.is_relative_to(self.root):
            raise WorldStoreError("La ruta de caché escapa de world-cache/v1")

    def _atomic_write(self, destination: Path, content: bytes) -> None:
        self._assert_inside_root(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._assert_inside_root(destination.parent)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".pending-", dir=destination.parent
        )
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except Exception:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            raise
