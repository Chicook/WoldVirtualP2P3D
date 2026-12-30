"""Keep active Windows launchers on the managed Python runtime."""
from __future__ import annotations

from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[2]
TOOLS_DIR = SRC_DIR / "VSC#" / "Visor3Ddesarrollo"
LAUNCHERS = (
    TOOLS_DIR / "HerraMientas" / "Abrir_VistaPrevia.bat",
    TOOLS_DIR / "HerraMientas" / "Iniciar_Lucia_Visor.bat",
    TOOLS_DIR / "HerraMientas" / "Iniciar_Lucia_Visor.ps1",
    TOOLS_DIR / "HerraMientas" / "Lanzar_Lucia.bat",
    TOOLS_DIR / "HerraMientas" / "Lanzar_PCK_Completo.bat",
    TOOLS_DIR / "HerraMientas" / "Reconstruir_Visor.bat",
    TOOLS_DIR / "HerraMientas" / "Reiniciar_Lucia.bat",
    TOOLS_DIR / "WoldVirtual3DP2P3D" / "Iniciar_Lucia_Visor.ps1",
    TOOLS_DIR / "WoldVirtual3DP2P3D" / "Desarrollo" / "HerraMientas" / "Abrir_VistaPrevia.bat",
)


def test_active_windows_launchers_use_only_managed_python_paths() -> None:
    for launcher in LAUNCHERS:
        text = launcher.read_text(encoding="utf-8").casefold()
        assert ".dev" in text, f"{launcher.name} no referencia el entorno administrado"
        assert "lc_stm\\python" not in text, f"{launcher.name} usa un runtime Python obsoleto"
        assert 'set "py=python"' not in text, f"{launcher.name} cae al Python global"


def test_managed_python_version_is_pinned_in_environment_manager() -> None:
    dev_dir = SRC_DIR.parent.parent / ".dev"
    manager = (dev_dir / "modulos" / "entorno.py").read_text(encoding="utf-8")
    assert 'version == "Python 3.15.2"' in manager
