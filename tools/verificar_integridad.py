#!/usr/bin/env python3
"""Puerta de integridad de fuente (F14): detecta residuos de merge y colisiones GDScript.

No necesita Godot ni .NET: son comprobaciones deterministas y baratas que se pueden ejecutar
antes de cada commit y en CI. El arranque real (dotnet build y Godot headless) sigue siendo
la puerta completa; esta cubre los dos fallos que pasaron inadvertidos la semana del 14-20
de diciembre de 2026: marcadores de conflicto versionados y declaraciones GDScript duplicadas
por concatenación de versiones (caso `gdscrip/Red.gd`).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RUTA_SRC = Path("VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src")
RUTA_MTBGT = RUTA_SRC / "MTBGT/WoldVirtualP2P3D"

_SUFIJOS_TEXTO = {
    ".gd", ".tscn", ".tres", ".gdshader", ".cs", ".csproj", ".props", ".targets",
    ".py", ".json", ".yml", ".yaml", ".md", ".txt", ".cfg", ".sh", ".ps1",
    ".toml", ".ini", ".bat", ".godot", ".sln",
}
_DIRS_IGNORADAS = {".git", ".godot", ".dev", "__pycache__", ".pytest_cache", "node_modules", "Actualizaciones"}

_SUFIJOS_XML_PROYECTO = {".csproj", ".props", ".targets"}
_RE_CONFLICTO = re.compile(r"^(<{7}|={7}|>{7})(?: |$)", re.MULTILINE)
_RE_DECL_GD = re.compile(r"^(?:static\s+var|var|const|static\s+func|func)\s+([A-Za-z_]\w*)")
_CAMPOS_VERSION = ("version", "motor", "pck_sha256", "pck_bytes", "fecha")


def _archivos_versionados(raiz: Path, rutas: list[Path]) -> list[Path]:
    try:
        salida = subprocess.run(
            ["git", "-C", str(raiz), "ls-files", "-z", "--", *[str(r) for r in rutas]],
            check=True,
            capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        encontrados: list[Path] = []
        for ruta in rutas:
            objetivo = raiz / ruta
            if objetivo.is_file():
                encontrados.append(objetivo)
            elif objetivo.is_dir():
                for p in objetivo.rglob("*"):
                    if p.is_file() and not (_DIRS_IGNORADAS & set(p.parts)):
                        encontrados.append(p)
        return encontrados
    return [raiz / rel for rel in salida.decode("utf-8", "replace").split("\0") if rel]


def _es_texto(ruta: Path) -> bool:
    if ruta.suffix.lower() in _SUFIJOS_TEXTO:
        return True
    return ruta.name in {"README", "LICENSE", ".gitignore", ".gitattributes", ".editorconfig"}


def _leer(ruta: Path) -> str | None:
    try:
        if ruta.stat().st_size > 5 * 1024 * 1024:
            return None
        return ruta.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def buscar_conflictos(raiz: Path, rutas: list[Path]) -> list[str]:
    problemas: list[str] = []
    for ruta in _archivos_versionados(raiz, rutas):
        if not _es_texto(ruta):
            continue
        contenido = _leer(ruta)
        if contenido is None:
            continue
        for m in _RE_CONFLICTO.finditer(contenido):
            linea = contenido.count("\n", 0, m.start()) + 1
            problemas.append(f"marcador de conflicto en {ruta.relative_to(raiz).as_posix()}:{linea}")
    return problemas


def buscar_xml_proyecto_invalido(raiz: Path, rutas: list[Path]) -> list[str]:
    problemas: list[str] = []
    for ruta in _archivos_versionados(raiz, rutas):
        if ruta.suffix.lower() not in _SUFIJOS_XML_PROYECTO:
            continue
        try:
            ET.fromstring(ruta.read_text(encoding="utf-8", errors="replace"))
        except (OSError, ET.ParseError) as exc:
            pos = getattr(exc, "position", None)
            donde = f":{pos[0]}" if pos else ""
            problemas.append(
                f"XML de proyecto invalido en {ruta.relative_to(raiz).as_posix()}{donde}: {exc}"
            )
    return problemas


def buscar_duplicados_gdscript(raiz: Path, proyecto: Path | None = None) -> list[str]:
    problemas: list[str] = []
    base = proyecto or (raiz / RUTA_MTBGT)
    if not base.is_dir():
        return problemas
    for ruta in sorted(base.rglob("*.gd")):
        if _DIRS_IGNORADAS & set(ruta.parts):
            continue
        contenido = _leer(ruta)
        if contenido is None:
            continue
        vistos: dict[str, int] = {}
        for numero, linea in enumerate(contenido.splitlines(), 1):
            m = _RE_DECL_GD.match(linea)
            if not m:
                continue
            nombre = m.group(1)
            if nombre in vistos:
                problemas.append(
                    f"declaracion GDScript duplicada '{nombre}' en "
                    f"{ruta.relative_to(raiz).as_posix()}:{numero} (ya en :{vistos[nombre]})"
                )
            else:
                vistos[nombre] = numero
    return problemas


def verificar_version(raiz: Path) -> list[str]:
    problemas: list[str] = []
    src = raiz / RUTA_SRC
    esperado = src / "VERSION.json"
    if not esperado.is_file():
        return [f"falta {RUTA_SRC.as_posix()}/VERSION.json"]
    candidatos = [
        p for p in src.rglob("VERSION.json")
        if p.is_file() and not (_DIRS_IGNORADAS & set(p.relative_to(src).parts))
    ]
    for extra in candidatos:
        if extra.resolve() != esperado.resolve():
            problemas.append(f"VERSION.json duplicado: {extra.relative_to(raiz).as_posix()}")
    try:
        datos = json.loads(esperado.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return problemas + [f"VERSION.json invalido: {exc}"]
    for campo in _CAMPOS_VERSION:
        if campo not in datos:
            problemas.append(f"VERSION.json sin campo '{campo}'")
    if "version" in datos and not re.match(r"^\d+\.\d+\.\d+$", str(datos["version"])):
        problemas.append(f"VERSION.json version no semver: {datos['version']!r}")
    return problemas


def verificar(raiz: Path | str = RAIZ) -> list[str]:
    raiz = Path(raiz).resolve()
    problemas = buscar_conflictos(raiz, [Path(".github"), Path("README.md"), Path("README_EN.md"), RUTA_SRC])
    problemas += buscar_xml_proyecto_invalido(raiz, [RUTA_SRC])
    problemas += buscar_duplicados_gdscript(raiz)
    problemas += verificar_version(raiz)
    return problemas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Puerta de integridad de fuente")
    parser.add_argument("--raiz", type=Path, default=RAIZ, help="raiz del repositorio")
    args = parser.parse_args(argv)
    problemas = verificar(args.raiz)
    if problemas:
        for problema in problemas:
            print(f"[integridad][FALLO] {problema}", file=sys.stderr)
        print(f"[integridad] RESULTADO: FALLO ({len(problemas)} hallazgo(s))", file=sys.stderr)
        return 1
    print("[integridad] RESULTADO: OK (0 conflictos, 0 XML de proyecto invalidos, 0 declaraciones GDScript duplicadas, version unica)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
