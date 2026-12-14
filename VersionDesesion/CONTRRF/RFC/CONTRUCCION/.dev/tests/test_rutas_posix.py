"""Tests unitarios de GestorRutas y resolución de rutas en .dev/modulos/rutas.py."""
from __future__ import annotations

import os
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


def test_interprete_venv_windows_usa_scripts(monkeypatch) -> None:
    """D3: en Windows el intérprete del venv vive en Scripts/python.exe."""
    monkeypatch.setattr(os, "name", "nt")
    gestor = GestorRutas(DEV_DIR)
    assert gestor.VENV_PYTHON == gestor.VENV_DIR / "Scripts" / "python.exe"
    assert gestor.VENV_PYTHONW == gestor.VENV_DIR / "Scripts" / "pythonw.exe"
    assert gestor.PYTHON_EXE == gestor.PYTHON_DIR / "python.exe"


def test_interprete_venv_posix_usa_bin(monkeypatch) -> None:
    """D3: en Linux/POSIX el venv se crea con bin/python (como el workflow de CI)."""
    monkeypatch.setattr(os, "name", "posix")
    gestor = GestorRutas(DEV_DIR)
    assert gestor.VENV_PYTHON == gestor.VENV_DIR / "bin" / "python"
    assert gestor.VENV_PYTHONW == gestor.VENV_DIR / "bin" / "python"
    assert gestor.PYTHON_EXE == gestor.PYTHON_DIR / "bin" / "python"
    # El confinamiento Zero Trust se mantiene idéntico en ambas plataformas.
    assert gestor.DEV_DIR in gestor.VENV_PYTHON.parents
    assert gestor.DEV_DIR in gestor.PYTHON_EXE.parents


def test_interprete_por_defecto_coincide_con_la_plataforma_actual() -> None:
    """La instancia canónica RUTAS debe reflejar el SO anfitrión real."""
    gestor = GestorRutas(DEV_DIR)
    if os.name == "nt":
        assert gestor.VENV_PYTHON.name == "python.exe"
        assert gestor.VENV_PYTHON.parent.name == "Scripts"
    else:
        assert gestor.VENV_PYTHON.name == "python"
        assert gestor.VENV_PYTHON.parent.name == "bin"
