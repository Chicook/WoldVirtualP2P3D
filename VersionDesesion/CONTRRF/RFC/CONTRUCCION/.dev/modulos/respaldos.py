"""Inventario y verificación de ZIPs de respaldo sin publicar ni borrar.

El creador trabaja con una allowlist explícita de archivos, calcula SHA-256 por
streaming y vuelve a comprobar el contenedor. No crea ZIPs de directorios
enteros ni toca la API de Releases; la publicación y retirada son pasos aparte.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO, Dict, Iterable, List, Sequence

VERSION_MANIFIESTO = 1
MAX_ENTRADAS = 100_000
MAX_BYTES_ARCHIVO = 8 * 1024 * 1024 * 1024
MAX_BYTES_TOTAL = 40 * 1024 * 1024 * 1024
CHUNK = 1024 * 1024
PATRONES_SENSIBLES = (
    re.compile(r"(?i)(?:^|[/\\])(?:credentials?|secrets?|tokens?|private[_-]?keys?|wallet|seed)(?:[/\\.]|$)"),
    re.compile(r"(?i)(?:^|[/\\])(?:test_user_data|datos_usuario|appdata|profiles?|perfil_real)(?:[/\\]|$)"),
    re.compile(r"(?i)(?:\.pem|\.pfx|\.p12|\.key|\.token|\.env(?:\.|$)|\.cid)$"),
)


class BackupError(ValueError):
    """El manifiesto o paquete no cumple las condiciones de seguridad."""


def _sha256(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _ruta_relativa_segura(root: Path, candidate: Path) -> str:
    raw_relative = candidate if not candidate.is_absolute() else None
    raw_text = (raw_relative.as_posix() if raw_relative is not None else str(candidate)).replace("\\", "/")
    if raw_relative is not None:
        parts = raw_text.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            raise BackupError("ruta relativa inválida")
    if raw_relative is not None and any(p.search(raw_text) for p in PATRONES_SENSIBLES):
        raise BackupError("la allowlist contiene una ruta de credenciales/datos locales")
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise BackupError("archivo debe permanecer dentro del origen") from exc
    actual = candidate
    while actual != root:
        if actual.is_symlink():
            raise BackupError("no se admiten symlinks en el manifiesto")
        actual = actual.parent
    try:
        full = candidate.resolve(strict=True)
    except OSError as exc:
        raise BackupError("archivo de allowlist inexistente o ilegible") from exc
    if root not in full.parents or not full.is_file():
        raise BackupError("cada archivo debe ser regular y permanecer dentro del origen")
    relativa = full.relative_to(root).as_posix()
    ruta = PurePosixPath(relativa)
    if ruta.is_absolute() or any(parte in {"", ".", ".."} for parte in ruta.parts):
        raise BackupError("ruta relativa inválida")
    if any(p.search('/' + relativa) for p in PATRONES_SENSIBLES):
        raise BackupError("la allowlist contiene una ruta de credenciales/datos locales")
    return relativa


def _hash_zip_entry(entry: BinaryIO) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with entry as stream:
        while chunk := stream.read(CHUNK):
            size += len(chunk)
            if size > MAX_BYTES_ARCHIVO:
                raise BackupError("entrada ZIP supera el límite configurado")
            digest.update(chunk)
    return digest.hexdigest(), size


def _objeto_sin_claves_duplicadas(pairs: list[tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BackupError("el manifiesto contiene claves JSON duplicadas")
        result[key] = value
    return result


def crear_inventario(
    root: Path,
    files: Iterable[Path],
    output_zip: Path,
    *,
    source_commit: str,
    release_tag: str,
    classification: str,
) -> Dict[str, Any]:
    """Crea un ZIP desde paths explícitos; verifica hashes y CRC antes de retornar."""
    root = Path(root).resolve(strict=True)
    output_zip = Path(output_zip).resolve()
    if output_zip == root or root in output_zip.parents:
        raise BackupError("el ZIP de salida debe quedar fuera del árbol de origen")
    if not re.fullmatch(r"[0-9a-f]{40,64}", source_commit):
        raise BackupError("source_commit debe ser SHA Git completo en minúsculas")
    if not release_tag or len(release_tag) > 128 or any(c in release_tag for c in "\r\n\x00"):
        raise BackupError("release_tag inválido")
    if classification not in {"source", "runtime", "published_artifact", "documentation"}:
        raise BackupError("classification no permitida")

    normalized: Dict[str, Path] = {}
    for candidate in files:
        candidate = Path(candidate)
        if not candidate.is_absolute():
            candidate = root / candidate
        relative = _ruta_relativa_segura(root, candidate)
        if relative in normalized:
            raise BackupError("la allowlist contiene rutas repetidas")
        normalized[relative] = candidate.resolve(strict=True)
        if len(normalized) > MAX_ENTRADAS:
            raise BackupError("la allowlist supera el máximo de entradas")
    if not normalized:
        raise BackupError("la allowlist está vacía")

    rows: List[Dict[str, Any]] = []
    total = 0
    for name in sorted(normalized):
        sha, size = _sha256(normalized[name])
        if size > MAX_BYTES_ARCHIVO:
            raise BackupError("archivo supera el límite configurado")
        total += size
        if total > MAX_BYTES_TOTAL:
            raise BackupError("total del respaldo supera el límite configurado")
        rows.append({"path": name, "size": size, "sha256": sha})

    manifest: Dict[str, Any] = {
        "schema_version": VERSION_MANIFIESTO,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": source_commit,
        "release_tag_reference": release_tag,
        "classification": classification,
        "entry_count": len(rows),
        "total_size_bytes": total,
        "files": rows,
    }
    if output_zip.exists():
        raise BackupError("el ZIP de salida ya existe; no se sobrescriben respaldos")
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_zip.with_name(output_zip.name + ".tmp")
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=6, allowZip64=True) as archive:
            for row in rows:
                archive.write(normalized[row["path"]], row["path"])
            archive.writestr("BACKUP-MANIFEST.json", json.dumps(
                manifest, ensure_ascii=False, sort_keys=True, indent=2
            ) + "\n")
        verificar_inventario(temporary, expected_commit=source_commit)
        os.replace(temporary, output_zip)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    manifest["archive_sha256"], manifest["archive_size_bytes"] = _sha256(output_zip)
    return manifest


def verificar_inventario(zip_path: Path, *, expected_commit: str | None = None) -> Dict[str, Any]:
    """Valida CRC, rutas, duplicados, límites y SHA-256 contra el manifiesto ZIP."""
    zip_path = Path(zip_path).resolve(strict=True)
    with zipfile.ZipFile(zip_path, "r") as archive:
        entries = archive.infolist()
        if len(entries) > MAX_ENTRADAS + 1:
            raise BackupError("ZIP supera el máximo de entradas")
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)):
            raise BackupError("ZIP contiene rutas duplicadas")
        if any(PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
               or any(part in {"", "."} for part in name.split("/"))
               or "\\" in name or "\x00" in name for name in names):
            raise BackupError("ZIP contiene una ruta de extracción insegura")
        expanded_total = 0
        for entry in entries:
            if entry.file_size > MAX_BYTES_ARCHIVO:
                raise BackupError("entrada ZIP supera el límite configurado")
            expanded_total += entry.file_size
            if expanded_total > MAX_BYTES_TOTAL + 4 * 1024 * 1024:
                raise BackupError("tamaño expandido ZIP supera el límite configurado")
        if "BACKUP-MANIFEST.json" not in names:
            raise BackupError("falta BACKUP-MANIFEST.json")
        if archive.getinfo("BACKUP-MANIFEST.json").file_size > 4 * 1024 * 1024:
            raise BackupError("manifiesto supera el límite configurado")
        if archive.testzip() is not None:
            raise BackupError("falló la comprobación CRC del ZIP")
        try:
            manifest = json.loads(archive.read("BACKUP-MANIFEST.json"), object_pairs_hook=_objeto_sin_claves_duplicadas)
        except (json.JSONDecodeError, KeyError) as exc:
            raise BackupError("manifiesto JSON inválido") from exc
        if not isinstance(manifest, dict) or manifest.get("schema_version") != VERSION_MANIFIESTO:
            raise BackupError("versión de manifiesto no soportada")
        if not re.fullmatch(r"[0-9a-f]{40,64}", str(manifest.get("source_commit", ""))):
            raise BackupError("source_commit inválido en el manifiesto")
        if manifest.get("classification") not in {"source", "runtime", "published_artifact", "documentation"}:
            raise BackupError("classification inválida en el manifiesto")
        if expected_commit is not None and manifest.get("source_commit") != expected_commit:
            raise BackupError("source_commit no coincide con lo esperado")
        rows = manifest.get("files")
        if not isinstance(rows, list) or not rows or len(rows) + 1 != len(entries):
            raise BackupError("la lista del manifiesto no coincide con las entradas ZIP")
        indexed: Dict[str, Dict[str, Any]] = {}
        total = 0
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("path"), str):
                raise BackupError("registro de archivo inválido")
            name = row["path"]
            if name == "BACKUP-MANIFEST.json" or name in indexed:
                raise BackupError("ruta duplicada o reservada en el manifiesto")
            if (PurePosixPath(name).is_absolute() or "\\" in name or "\x00" in name
                    or any(part in {"", ".", ".."} for part in name.split("/"))
                    or any(p.search('/' + name) for p in PATRONES_SENSIBLES)):
                raise BackupError("ruta insegura o sensible en el manifiesto")
            if not re.fullmatch(r"[0-9a-f]{64}", str(row.get("sha256", ""))):
                raise BackupError("SHA-256 inválido en el manifiesto")
            info = archive.getinfo(name)
            if info.file_size > MAX_BYTES_ARCHIVO:
                raise BackupError("entrada ZIP supera el límite configurado")
            digest, size = _hash_zip_entry(archive.open(info, "r"))
            if digest != row["sha256"] or size != row.get("size") or size != info.file_size:
                raise BackupError("hash o tamaño de entrada no coincide")
            indexed[name] = row
            total += size
            if total > MAX_BYTES_TOTAL:
                raise BackupError("total ZIP supera el límite configurado")
        if set(names) - {"BACKUP-MANIFEST.json"} != set(indexed):
            raise BackupError("hay entradas no descritas por el manifiesto")
        if total != manifest.get("total_size_bytes") or len(indexed) != manifest.get("entry_count"):
            raise BackupError("resumen del manifiesto no coincide con las entradas")
        manifest["archive_sha256"], manifest["archive_size_bytes"] = _sha256(zip_path)
        return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inventaría y verifica paquetes ZIP de respaldo de .dev.")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="crea ZIP desde una allowlist de rutas")
    create.add_argument("root", type=Path)
    create.add_argument("files_from", type=Path, help="un path relativo por línea")
    create.add_argument("zip_path", type=Path)
    create.add_argument("--commit", required=True)
    create.add_argument("--tag", required=True)
    create.add_argument("--classification", required=True,
                        choices=("source", "runtime", "published_artifact", "documentation"))
    verify = commands.add_parser("verify", help="verifica CRC y SHA-256 de un ZIP ya existente")
    verify.add_argument("zip_path", type=Path)
    verify.add_argument("--commit")
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            raw_paths = args.files_from.read_text(encoding="utf-8-sig").splitlines()
            file_paths = [line.strip() for line in raw_paths if line.strip() and not line.lstrip().startswith("#")]
            result = crear_inventario(args.root, file_paths, args.zip_path,
                                      source_commit=args.commit, release_tag=args.tag,
                                      classification=args.classification)
        else:
            result = verificar_inventario(args.zip_path, expected_commit=args.commit)
    except (OSError, BackupError, zipfile.BadZipFile, RuntimeError) as exc:
        print(json.dumps({"valid": False, "error": type(exc).__name__}, ensure_ascii=False))
        return 2
    print(json.dumps({"valid": True, **result}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["BackupError", "crear_inventario", "verificar_inventario", "main"]
