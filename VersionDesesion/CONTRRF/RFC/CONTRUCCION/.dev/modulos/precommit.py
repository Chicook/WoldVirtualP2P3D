"""Ejecución del hook de pre-commit desde el ``.dev`` canónico.

La configuración vive en ``.dev/pre-commit-config.yaml`` y el guard en
``.dev/hooks/pre_commit.py``. La raíz no necesita copia: se ejecuta con
``--config`` o directamente el guard.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Tuple

from .rutas import DEV_DIR, VENV_PYTHON

CONFIG = DEV_DIR / "pre-commit-config.yaml"
HOOK = DEV_DIR / "hooks" / "pre_commit.py"


def _python() -> Path:
    return VENV_PYTHON if VENV_PYTHON.is_file() else Path(sys.executable)


def ejecutar() -> int:
    """Ejecuta el guard (sin depender de la herramienta pre-commit)."""
    return subprocess.call([str(_python()), str(HOOK)])


def instalar() -> Tuple[bool, str]:
    """Instala el hook git usando la configuración de .dev."""
    if not CONFIG.is_file():
        return False, f"falta la configuración: {CONFIG}"
    try:
        resultado = subprocess.run(
            [str(_python()), "-m", "pre_commit", "install", "--config", str(CONFIG)],
            capture_output=True,
            text=True,
            errors="replace",
        )
    except OSError as error:
        return False, f"no se pudo ejecutar pre-commit: {error}"

    if resultado.returncode == 0:
        return True, f"[OK] Hook instalado con {CONFIG}"
    detalle = ((resultado.stdout or "") + (resultado.stderr or "")).strip()
    return False, (
        "pre-commit no está instalado en .dev/venv; el guard puede ejecutarse "
        f"igual con: python .dev/hooks/pre_commit.py\n{detalle[-400:]}"
    )
