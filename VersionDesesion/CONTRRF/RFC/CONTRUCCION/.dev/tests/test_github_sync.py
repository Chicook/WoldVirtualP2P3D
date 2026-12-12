"""Tests unitarios de la centralización de workflows en .dev/modulos/github_actions.py."""
from __future__ import annotations

import sys
from pathlib import Path

DEV_DIR = Path(__file__).resolve().parent.parent
if str(DEV_DIR) not in sys.path:
    sys.path.insert(0, str(DEV_DIR))

from modulos.github_actions import sincronizar_github_workflows  # noqa: E402
from modulos.rutas import DEV_GITHUB_WORKFLOWS_DIR, REPO_GITHUB_DIR  # noqa: E402


def test_github_workflows_canonicos_en_dev_sin_raiz() -> None:
    """En modo por defecto, .dev/.github/workflows contiene ci.yml y stm_def.yml y la raíz queda limpia."""
    res = sincronizar_github_workflows(eliminar_de_raiz=False, exportar_a_raiz=False)
    assert res["errores"] == []
    assert "ci.yml" in res["canonicos"]
    assert "stm_def.yml" in res["canonicos"]
    assert DEV_GITHUB_WORKFLOWS_DIR.is_dir()
    assert not REPO_GITHUB_DIR.exists()
