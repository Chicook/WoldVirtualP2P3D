"""Pruebas aisladas del sincronizador de workflows de .dev."""
from pathlib import Path

import modulos.entorno as entorno


def _configurar_rutas_temporales(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    workflows_dev = raiz / ".dev" / ".github" / "workflows"
    workflows_raiz = raiz / ".github" / "workflows"
    workflows_dev.mkdir(parents=True)
    workflows_raiz.mkdir(parents=True)
    monkeypatch.setattr(entorno, "DEV_GITHUB_WORKFLOWS_DIR", workflows_dev)
    monkeypatch.setattr(entorno, "REPO_GITHUB_WORKFLOWS_DIR", workflows_raiz)
    monkeypatch.setattr(entorno, "REPO_GITHUB_DIR", raiz / ".github")
    return workflows_dev, workflows_raiz, raiz / ".github"


def test_no_sobrescribe_fuente_canonica_si_hay_divergencia(tmp_path, monkeypatch):
    dev, raiz, _ = _configurar_rutas_temporales(tmp_path, monkeypatch)
    (dev / "ci.yml").write_text("name: canonico\n", encoding="utf-8")
    (raiz / "ci.yml").write_text("name: divergente\n", encoding="utf-8")

    resultado = entorno.sincronizar_github_workflows(eliminar_de_raiz=False)

    assert resultado["divergencias"] == ["ci.yml"]
    assert resultado["errores"]
    assert (dev / "ci.yml").read_text(encoding="utf-8") == "name: canonico\n"
    assert (raiz / "ci.yml").read_text(encoding="utf-8") == "name: divergente\n"


def test_exporta_sin_pisar_y_reporta_workflows_obsoletos(tmp_path, monkeypatch):
    dev, raiz, _ = _configurar_rutas_temporales(tmp_path, monkeypatch)
    (dev / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    (raiz / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    (raiz / "legacy.yml").write_text("name: legacy\n", encoding="utf-8")

    resultado = entorno.sincronizar_github_workflows(
        eliminar_de_raiz=False, exportar_a_raiz=True
    )

    assert resultado["exportados_a_raiz"] is False
    assert resultado["errores"]
    assert resultado["obsoletos_en_raiz"] == ["legacy.yml"]
    assert (raiz / "legacy.yml").is_file()
    assert (raiz / "ci.yml").read_text(encoding="utf-8") == "name: ci\n"


def test_centralizar_conserva_archivos_ajenos_en_github(tmp_path, monkeypatch):
    dev, raiz, github = _configurar_rutas_temporales(tmp_path, monkeypatch)
    (dev / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    (raiz / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    archivo_ajeno = github / "CODEOWNERS"
    archivo_ajeno.write_text("* @owners\n", encoding="utf-8")

    resultado = entorno.sincronizar_github_workflows()

    assert resultado["eliminados_de_raiz"] is True
    assert archivo_ajeno.read_text(encoding="utf-8") == "* @owners\n"
    assert github.is_dir()


def test_no_elimina_workflow_raiz_divergente_al_centralizar(tmp_path, monkeypatch):
    dev, raiz, _ = _configurar_rutas_temporales(tmp_path, monkeypatch)
    (dev / "ci.yml").write_text("name: canonico\n", encoding="utf-8")
    (raiz / "ci.yml").write_text("name: distinto\n", encoding="utf-8")

    resultado = entorno.sincronizar_github_workflows()

    assert resultado["errores"]
    assert (raiz / "ci.yml").is_file()
    assert (raiz / "ci.yml").read_text(encoding="utf-8") == "name: distinto\n"
