"""Tests unitarios de sincronizar_github_workflows() en .dev/modulos/entorno.py."""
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


def test_despliegue_copia_canonicos_a_raiz_y_sincronizar_la_retira(monkeypatch, tmp_path) -> None:
    """D2: desplegar copia lo canónico a /.github/workflows (descubrimiento de
    GitHub Actions) y sincronizar absorbe + retira la raíz solo con respaldo.
    Se usa una raíz falsa para no activar CI real durante el test."""
    from modulos import github_actions

    raiz_falsa = tmp_path / ".github"
    monkeypatch.setattr(github_actions, "REPO_GITHUB_DIR", raiz_falsa)

    res = github_actions.desplegar_github_workflows()
    assert res["errores"] == []
    assert "ci.yml" in res["exportados"]
    assert "stm_def.yml" in res["exportados"]
    for nombre in res["exportados"]:
        assert (raiz_falsa / "workflows" / nombre).read_bytes() == (
            DEV_GITHUB_WORKFLOWS_DIR / nombre
        ).read_bytes()

    res_s = github_actions.sincronizar_github_workflows(eliminar_de_raiz=True)
    assert res_s["errores"] == []
    assert res_s["eliminados_de_raiz"] is True
    assert not raiz_falsa.exists()


def test_sincronizar_no_borra_raiz_si_falla_el_respaldo(monkeypatch, tmp_path) -> None:
    """Si la absorción hacia .dev falla, la raíz NO se elimina (safe-by-default)."""
    from modulos import github_actions

    raiz_falsa = tmp_path / ".github"
    (raiz_falsa / "workflows").mkdir(parents=True)
    huesped = raiz_falsa / "workflows" / "solo_en_raiz.yml"
    huesped.write_text("name: solo-en-raiz\n", encoding="utf-8")
    monkeypatch.setattr(github_actions, "REPO_GITHUB_DIR", raiz_falsa)

    def copy2_roto(*_args, **_kwargs):
        raise OSError("fallo de copia simulado")

    monkeypatch.setattr(github_actions.shutil, "copy2", copy2_roto)

    res = github_actions.sincronizar_github_workflows(eliminar_de_raiz=True)
    assert res["eliminados_de_raiz"] is False
    assert res["errores"]
    assert huesped.is_file()
    assert not (DEV_GITHUB_WORKFLOWS_DIR / "solo_en_raiz.yml").exists()
