"""Pruebas unitarias aisladas para el enrutador canónico de .dev."""
import sys
from pathlib import Path

_DEV_DIR = Path(__file__).resolve().parents[3] / ".dev"
if str(_DEV_DIR) not in sys.path:
    sys.path.insert(0, str(_DEV_DIR))

from modulos.rutas import (
    DEV_DIR,
    GODOT_PROY_DIR,
    PYTHON_EXE,
    REPO_ROOT,
    RUTAS,
    GestorRutas,
)


def test_instancia_canonica_deriva_dev_y_checkout_desde_el_modulo() -> None:
    modulo = Path(__file__).resolve().parents[3] / ".dev" / "modulos"

    assert RUTAS.MODULOS_DIR == modulo
    assert RUTAS.DEV_DIR == modulo.parent
    assert RUTAS.REPO_ROOT == modulo.parent.parent.parent.parent.parent.parent
    assert DEV_DIR == RUTAS.DEV_DIR
    assert REPO_ROOT == RUTAS.REPO_ROOT


def test_rutas_de_python_y_configuracion_se_mantienen_dentro_de_dev() -> None:
    rutas_dev = (
        RUTAS.PYTHON_DIR,
        RUTAS.PYTHON_EXE,
        RUTAS.VENV_DIR,
        RUTAS.VENV_PYTHON,
        RUTAS.PYTEST_CACHE_DIR,
        RUTAS.RUFF_CACHE_DIR,
        RUTAS.PYCACHE_DIR,
        RUTAS.PIP_CACHE_DIR,
        RUTAS.DEV_GITHUB_WORKFLOWS_DIR,
        RUTAS.DEV_PYTEST_INI,
    )

    assert PYTHON_EXE == RUTAS.PYTHON_DIR / "python.exe"
    assert all(ruta == RUTAS.DEV_DIR or RUTAS.DEV_DIR in ruta.parents for ruta in rutas_dev)


def test_resolucion_relativa_desde_dev_y_desde_repo() -> None:
    assert RUTAS.desde_dev("modulos", "rutas.py") == RUTAS.MODULOS_DIR / "rutas.py"
    assert RUTAS.desde_repo("VersionDesesion", "CONTRRF") == (
        RUTAS.REPO_ROOT / "VersionDesesion" / "CONTRRF"
    )


def test_rutas_de_producto_se_resuelven_dentro_del_checkout() -> None:
    rutas_producto = (
        RUTAS.TLLDCD_SRC,
        RUTAS.BLOCKCHAIN_SCRIPT,
        RUTAS.LUCIA_SCRIPT,
        RUTAS.VISOR_CSPROJ,
        RUTAS.GODOT_PROY_DIR,
        RUTAS.GODOT_PROJECT_FILE,
    )

    assert GODOT_PROY_DIR == RUTAS.GODOT_PROY_DIR
    assert all(RUTAS.asegurar_en_repositorio(ruta) for ruta in rutas_producto)


def test_rechaza_rutas_que_salen_del_checkout() -> None:
    exterior = RUTAS.REPO_ROOT.parent / "fuera-del-checkout"

    assert not RUTAS.asegurar_en_repositorio(exterior)


def test_instancia_personalizada_deriva_toda_la_jerarquia(tmp_path: Path) -> None:
    dev_temporal = tmp_path / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / ".dev"
    rutas = GestorRutas(dev_temporal)

    assert rutas.DEV_DIR == dev_temporal.resolve()
    assert rutas.REPO_ROOT == tmp_path.resolve()
    assert rutas.PYCACHE_DIR == dev_temporal.resolve() / "pycache"
    assert rutas.GODOT_PROJECT_FILE == (
        rutas.TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D" / "project.godot"
    )


def test_validador_de_frontera_acepta_la_jerarquia_canonica() -> None:
    correcta, errores = RUTAS.validar_frontera_carpetas()

    assert correcta
    assert errores == []
