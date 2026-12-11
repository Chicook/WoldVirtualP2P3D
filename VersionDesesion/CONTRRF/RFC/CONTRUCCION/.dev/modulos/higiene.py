"""Higiene de la raíz del repositorio.

Las herramientas y dependencias viven en
``VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev``. La raíz solo debe contener
código, documentación y configuración del repositorio. Este módulo detecta
carpetas de entorno o de compilación dispersas y evita que vuelvan.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from .rutas import DEV_DIR, REPO_ROOT

# Entradas legítimas en la raíz.
PERMITIDOS = {
    ".git",
    ".github",
    ".gitignore",
    ".gitattributes",
    ".pre-commit-config.yaml",
    "LICENSE",
    "README.md",
    "README_EN.md",
    "VersionDesesion",
}

# Carpetas que, si aparecen en la raíz, son herramientas/dependencias dispersas.
SOSPECHOSOS = {
    ".dev",
    "_build",
    "build",
    "bin",
    "obj",
    "node_modules",
    ".venv",
    "venv",
    ".pytest_cache",
    ".ruff_cache",
    "pycache",
    ".python",
}


def revisar_raiz() -> Dict[str, object]:
    """Devuelve los extras de la raíz y si alguno es una carpeta de entorno."""
    extras: List[str] = []
    sospechosos: List[str] = []

    for entrada in sorted(REPO_ROOT.iterdir(), key=lambda p: p.name.lower()):
        nombre = entrada.name
        if nombre in PERMITIDOS:
            continue
        extras.append(nombre)
        if nombre.lower() in SOSPECHOSOS:
            sospechosos.append(nombre)

    return {
        "raiz": str(REPO_ROOT),
        "dev_canonico": str(DEV_DIR),
        "dev_canonico_existe": DEV_DIR.is_dir(),
        "extras": extras,
        "sospechosos": sospechosos,
        "ok": not sospechosos,
    }


def formatear_higiene(informe: Dict[str, object] | None = None) -> str:
    informe = informe or revisar_raiz()
    lineas = [
        f"Raíz: {informe['raiz']}",
        f".dev canónico: {informe['dev_canonico']} "
        f"({'presente' if informe['dev_canonico_existe'] else 'FALTA'})",
    ]
    if informe["sospechosos"]:
        lineas.append("Carpetas de entorno dispersas en la raíz:")
        lineas.extend(f"  - {nombre}" for nombre in informe["sospechosos"])
    if informe["extras"]:
        lineas.append("Otras entradas no canónicas (revisar):")
        lineas.extend(f"  - {nombre}" for nombre in informe["extras"])
    if not informe["extras"]:
        lineas.append("Sin entradas extra: la raíz está limpia.")
    return "\n".join(lineas)
