"""Tests unitarios de GestorRutas y resolución de rutas en .dev/modulos/rutas.py."""
from __future__ import annotations

import sys
from pathlib import Path

DEV_DIR = Path(__file__).resolve().parent.parent
if str(DEV_DIR) not in sys.path:
    sys.path.insert(0, str(DEV_DIR))

from modulos.rutas import GestorRutas, RUTAS  # noqa: E402


def test_gestor_rutas_confinado_en_dev() -> None:
    """GestorRutas debe resolver todos los intérpretes y cachés dentro de .dev."""
    gestor = GestorRutas(DEV_DIR)
    assert gestor.DEV_DIR == DEV_DIR.resolve()
    assert gestor.DEV_DIR in gestor.VENV_PYTHON.parents
    assert gestor.DEV_DIR in gestor.PYTHON_EXE.parents
    assert gestor.DEV_DIR in gestor.DEV_GITHUB_WORKFLOWS_DIR.parents
    assert gestor.REPO_ROOT == RUTAS.REPO_ROOT
