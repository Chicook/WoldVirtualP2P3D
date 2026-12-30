"""Bootstrap idempotente del entorno de desarrollo (``.dev``).

Crea ``.dev/venv`` si falta, comprueba que el intérprete y las dependencias
básicas (pytest/coverage) están disponibles y no toca nada si ya existe.
Toda la herramienta vive en ``CONTRUCCION/.dev``; la raíz del repositorio no
recibe carpetas de entorno.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Dict, Tuple

from .rutas import DEV_DIR, PYTHON_EXE, REQUIREMENTS_TXT, VENV_DIR, VENV_PYTHON

PAQUETES_BASE = ("pytest", "coverage")


def _python_base() -> Path:
    return PYTHON_EXE if PYTHON_EXE.is_file() else Path(sys.executable)


def estado_bootstrap() -> Dict[str, object]:
    return {
        "dev": str(DEV_DIR),
        "venv": str(VENV_DIR),
        "venv_existe": VENV_DIR.is_dir(),
        "venv_python": str(VENV_PYTHON),
        "venv_python_existe": VENV_PYTHON.is_file(),
        "requirements": str(REQUIREMENTS_TXT),
        "requirements_existe": REQUIREMENTS_TXT.is_file(),
        "python_base": str(_python_base()),
    }


def _comprobar_paquetes() -> Tuple[bool, str]:
    if not VENV_PYTHON.is_file():
        return False, "venv sin intérprete"

    codigo = "import " + ", ".join(PAQUETES_BASE) + "; print('ok')"
    resultado = subprocess.run(
        [str(VENV_PYTHON), "-c", codigo],
        capture_output=True,
        text=True,
        errors="replace",
    )
    if resultado.returncode == 0:
        return True, "pytest y coverage presentes"
    return False, "faltan pytest/coverage (instala requirements)"


def bootstrap() -> Tuple[bool, str]:
    """Crea el venv si falta; idempotente. Devuelve (ok, mensaje)."""
    if VENV_PYTHON.is_file():
        ok, detalle = _comprobar_paquetes()
        return True, f"[OK] .dev/venv ya existe ({detalle})."

    base = _python_base()
    if not base.is_file():
        return False, f"[ERROR] No hay intérprete base para crear el venv: {base}"

    try:
        resultado = subprocess.run(
            [str(base), "-m", "venv", str(VENV_DIR)],
            capture_output=True,
            text=True,
            errors="replace",
        )
    except OSError as error:
        return False, f"[ERROR] No se pudo crear .dev/venv: {error}"

    if resultado.returncode != 0:
        detalle = (resultado.stdout or "") + (resultado.stderr or "")
        return False, "[ERROR] venv no creado:\n" + "\n".join(
            linea for linea in detalle.splitlines() if linea.strip()
        )[-800:]

    ok, detalle = _comprobar_paquetes()
    if ok:
        return True, "[OK] .dev/venv creado; pytest y coverage presentes."

    sufijo = (
        f"\nInstala las dependencias con:\n  {VENV_PYTHON} -m pip install -r {REQUIREMENTS_TXT}"
        if REQUIREMENTS_TXT.is_file()
        else ""
    )
    return True, f"[OK] .dev/venv creado; {detalle}.{sufijo}"
