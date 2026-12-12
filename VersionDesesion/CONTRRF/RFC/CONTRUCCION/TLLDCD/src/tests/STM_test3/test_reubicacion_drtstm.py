"""Pruebas del subsistema RTS de reubicación (DRTSTM).

El subsistema vive en .dev/SubSistemaRTS/ReubicacionDRTSTM.py y es autónomo
(solo librería estándar), así que se carga por ruta y se ejecuta contra
sandbox temporales: nunca toca el repositorio real.
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

RUTA_SUBSISTEMA = (
    Path(__file__).resolve().parents[4]
    / ".dev"
    / "SubSistemaRTS"
    / "ReubicacionDRTSTM.py"
)


@pytest.fixture(scope="module")
def rts():
    assert RUTA_SUBSISTEMA.is_file(), f"Falta el subsistema: {RUTA_SUBSISTEMA}"
    spec = importlib.util.spec_from_file_location("rts_drtstm_pruebas", RUTA_SUBSISTEMA)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _canonico(dev: Path) -> Path:
    """Directorio canónico de workflows: junto al subsistema que los gestiona."""
    return dev / "SubSistemaRTS" / ".github" / "workflows"


def _sandbox(tmp_path: Path) -> tuple[Path, Path]:
    """Crea una raíz mínima con la jerarquía canónica y devuelve (raíz, .dev)."""
    raiz = tmp_path / "repo"
    dev = raiz / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / ".dev"
    _canonico(dev).mkdir(parents=True)
    (raiz / ".github" / "workflows").mkdir(parents=True)
    (raiz / "VersionDesesion").mkdir(exist_ok=True)
    for nombre in (".gitignore", ".gitattributes", "LICENSE", "README.md", "README_EN.md"):
        (raiz / nombre).write_text(f"canonico {nombre}\n", encoding="utf-8")
    return raiz, dev


def test_listar_sueltos_ignora_canonicos(rts, tmp_path):
    raiz, _ = _sandbox(tmp_path)
    (raiz / "suelto.txt").write_text("x", encoding="utf-8")
    (raiz / "_tmp_obra").mkdir()
    (raiz / ".pytest_cache").mkdir()

    sueltos = {p.name for p in rts.listar_sueltos_raiz(raiz)}

    assert sueltos == {"suelto.txt", "_tmp_obra", ".pytest_cache"}


def test_destino_clasifica_temporales_y_sueltos(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)

    assert rts.destino_reubicacion("_tmp_obra", raiz) == dev / "tmp" / "_tmp_obra"
    assert rts.destino_reubicacion("build", raiz) == dev / "tmp" / "build"
    assert rts.destino_reubicacion("salida.log", raiz) == dev / "tmp" / "salida.log"
    assert rts.destino_reubicacion("suelto.txt", raiz) == dev / "Reubicados" / "suelto.txt"


def test_reubicar_sin_aplicar_no_toca_disco(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / "suelto.txt").write_text("x", encoding="utf-8")

    res = rts.reubicar_sueltos_raiz(raiz=raiz)

    assert res["aplicar"] is False
    assert len(res["planificados"]) == 1
    assert res["movidos"] == []
    assert (raiz / "suelto.txt").is_file()
    assert not (dev / "Reubicados").exists()


def test_reubicar_aplica_y_preserva_canonicos(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / "suelto.txt").write_text("contenido", encoding="utf-8")
    (raiz / "_tmp_obra").mkdir()
    (raiz / "_tmp_obra" / "dato.bin").write_text("bin", encoding="utf-8")

    res = rts.reubicar_sueltos_raiz(aplicar=True, raiz=raiz)

    assert len(res["movidos"]) == 2
    assert res["conflictos"] == [] and res["errores"] == []
    assert not (raiz / "suelto.txt").exists()
    assert (dev / "Reubicados" / "suelto.txt").read_text(encoding="utf-8") == "contenido"
    assert (dev / "tmp" / "_tmp_obra" / "dato.bin").read_text(encoding="utf-8") == "bin"
    assert (raiz / "README.md").is_file()


def test_reubicar_conflicto_no_sobrescribe_salvo_forzar(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / "suelto.txt").write_text("nuevo", encoding="utf-8")
    previo = dev / "Reubicados" / "suelto.txt"
    previo.parent.mkdir(parents=True)
    previo.write_text("viejo", encoding="utf-8")

    res = rts.reubicar_sueltos_raiz(aplicar=True, raiz=raiz)
    assert len(res["conflictos"]) == 1
    assert (raiz / "suelto.txt").is_file()
    assert previo.read_text(encoding="utf-8") == "viejo"

    res = rts.reubicar_sueltos_raiz(aplicar=True, forzar=True, raiz=raiz)
    assert res["conflictos"] == [] and res["errores"] == []
    assert not (raiz / "suelto.txt").exists()
    assert previo.read_text(encoding="utf-8") == "nuevo"


def test_github_verificar_desplegar_y_detectar_desfase(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (_canonico(dev) / "ci.yml").write_text("canonico\n", encoding="utf-8")

    verif = rts.verificar_github(raiz)
    assert verif["canonicos"] == ["ci.yml"]
    assert verif["faltantes"] == ["ci.yml"]
    assert verif["desplegados"] == []

    res = rts.sincronizar_github_workflows(exportar_a_raiz=True, eliminar_de_raiz=False, raiz=raiz)
    assert res["exportados"] == ["ci.yml"]
    assert res["eliminados_de_raiz"] is False
    assert (raiz / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8") == "canonico\n"

    verif = rts.verificar_github(raiz)
    assert verif["desplegados"] == ["ci.yml"]
    assert verif["faltantes"] == [] and verif["desactualizados"] == []

    (raiz / ".github" / "workflows" / "ci.yml").write_text("editado\n", encoding="utf-8")
    assert rts.verificar_github(raiz)["desactualizados"] == ["ci.yml"]


def test_github_absorbe_respaldo_y_conserva_la_raiz(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    canonico = _canonico(dev) / "ci.yml"
    canonico.write_text("viejo\n", encoding="utf-8")
    os.utime(canonico, (1_000_000, 1_000_000))
    raiz_ci = raiz / ".github" / "workflows" / "ci.yml"
    raiz_ci.write_text("mas-nuevo\n", encoding="utf-8")
    os.utime(raiz_ci, (2_000_000, 2_000_000))

    res = rts.sincronizar_github_workflows(eliminar_de_raiz=False, exportar_a_raiz=False, raiz=raiz)

    assert res["absorbidos"] == ["ci.yml"]
    assert canonico.read_text(encoding="utf-8") == "mas-nuevo\n"
    assert raiz_ci.is_file(), "la raíz debe conservarse: GitHub Actions solo lee <raíz>/.github"
    assert res["eliminados_de_raiz"] is False

    res = rts.sincronizar_github_workflows(eliminar_de_raiz=True, exportar_a_raiz=False, raiz=raiz)
    assert res["eliminados_de_raiz"] is True
    assert not (raiz / ".github").exists()


def test_github_eliminacion_legado_absorbe_antes_de_borrar(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / ".github" / "workflows" / "solo-raiz.yml").write_text("x\n", encoding="utf-8")

    res = rts.sincronizar_github_workflows(eliminar_de_raiz=True, exportar_a_raiz=False, raiz=raiz)

    assert res["absorbidos"] == ["solo-raiz.yml"]
    assert (_canonico(dev) / "solo-raiz.yml").read_text(encoding="utf-8") == "x\n"
    assert res["eliminados_de_raiz"] is True
    assert not (raiz / ".github").exists()


def test_github_por_defecto_absorbe_y_deja_la_raiz_limpia(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / ".github" / "workflows" / "ci.yml").write_text("raiz\n", encoding="utf-8")

    res = rts.sincronizar_github_workflows(raiz=raiz)

    assert res["absorbidos"] == ["ci.yml"]
    assert res["exportados"] == []
    assert res["eliminados_de_raiz"] is True
    assert not (raiz / ".github").exists()
    assert (_canonico(dev) / "ci.yml").read_text(encoding="utf-8") == "raiz\n"


def test_traer_pytest_ini_mueve_de_raiz_a_dev(rts, tmp_path):
    raiz, dev = _sandbox(tmp_path)
    (raiz / "pytest.ini").write_text("[pytest]\ncache_dir = .pytest_cache\n", encoding="utf-8")

    movido = rts.traer_pytest_ini(raiz)

    assert movido is True
    assert not (raiz / "pytest.ini").exists()
    contenido = (dev / "pytest.ini").read_text(encoding="utf-8")
    assert "cache_dir" in contenido and "testpaths" in contenido


def test_limpiar_cache_raiz_borra_solo_caches(rts, tmp_path):
    raiz, _ = _sandbox(tmp_path)
    (raiz / ".pytest_cache").mkdir()
    (raiz / ".ruff_cache").mkdir()

    limpiado = rts.limpiar_cache_raiz(raiz)

    assert limpiado is True
    assert not (raiz / ".pytest_cache").exists()
    assert not (raiz / ".ruff_cache").exists()
    assert (raiz / "README.md").is_file()
