"""Tests unitarios de resolución de rutas POSIX/Linux y Windows en .dev/modulos/rutas.py."""
from __future__ import annotations

import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

DEV_DIR = Path(__file__).resolve().parent.parent
if str(DEV_DIR) not in sys.path:
    sys.path.insert(0, str(DEV_DIR))

from modulos.rutas import resolver_interpretes_dev  # noqa: E402


def test_rutas_posix_bin_python() -> None:
    """En entornos POSIX/Linux, VENV_PYTHON debe resolver a <DEV_DIR>/venv/bin/python."""
    dev_posix = PurePosixPath("/workspace/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev")
    res = resolver_interpretes_dev(dev_posix, es_windows=False)  # type: ignore[arg-type]

    assert res["venv_python"] == dev_posix / "venv" / "bin" / "python"
    assert res["venv_pythonw"] == dev_posix / "venv" / "bin" / "python"
    assert res["python_exe"] == dev_posix / ".python" / "bin" / "python3"
    assert str(res["venv_python"]).endswith("/.dev/venv/bin/python")


def test_rutas_windows_scripts_python() -> None:
    """En entornos Windows, VENV_PYTHON debe resolver a <DEV_DIR>/venv/Scripts/python.exe."""
    dev_win = PureWindowsPath(r"E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev")
    res = resolver_interpretes_dev(dev_win, es_windows=True)  # type: ignore[arg-type]

    assert res["venv_python"] == dev_win / "venv" / "Scripts" / "python.exe"
    assert res["venv_pythonw"] == dev_win / "venv" / "Scripts" / "pythonw.exe"
    assert res["python_exe"] == dev_win / ".python" / "python.exe"
