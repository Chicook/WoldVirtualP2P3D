"""F14 · Puerta de integridad de fuente: conflictos, GDScript duplicado y version unica.

Los tres defectos que motivaron esta puerta ocurrieron de verdad la semana del 14-20 de
diciembre de 2026: bloques duplicados al concatenar resoluciones (`Red.gd:13-35`), marcadores
de conflicto versionados en workflows y copias de `VERSION.json` fuera de la ruta canonica.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
RAIZ = SRC_DIR.parents[5]


def _cargar_herramienta():
    ruta = RAIZ / "tools" / "verificar_integridad.py"
    spec = importlib.util.spec_from_file_location("verificar_integridad", ruta)
    modulo = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo


integridad = _cargar_herramienta()


def test_arbol_actual_pasa_la_puerta_de_integridad():
    assert integridad.verificar(RAIZ) == []


def test_detecta_bloque_duplicado_de_var_estatica_gdscript(tmp_path: Path):
    proyecto = tmp_path / "proyecto"
    gd = proyecto / "gdscrip" / "Red.gd"
    gd.parent.mkdir(parents=True)
    gd.write_text(
        "extends RefCounted\n"
        "static var _objetivo_validado: Dictionary = {}\n"
        "static var _objetivo_validado: Dictionary = {}\n",
        encoding="utf-8",
    )
    problemas = integridad.buscar_duplicados_gdscript(tmp_path, proyecto)
    assert len(problemas) == 1
    assert "_objetivo_validado" in problemas[0]
    assert ":3" in problemas[0]


def test_no_confunde_variables_locales_indentadas(tmp_path: Path):
    proyecto = tmp_path / "proyecto"
    gd = proyecto / "gdscrip" / "ok.gd"
    gd.parent.mkdir(parents=True)
    gd.write_text(
        "extends Node\n"
        "func a() -> void:\n"
        "\tvar valor := 1\n"
        "\tvar valor := 2\n",
        encoding="utf-8",
    )
    assert integridad.buscar_duplicados_gdscript(tmp_path, proyecto) == []


def test_detecta_marcador_de_conflicto_en_workflow(tmp_path: Path):
    workflow = tmp_path / ".github" / "workflows" / "ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("jobs:\n<<<<<<< HEAD\n  a: 1\n=======\n  a: 2\n>>>>>>> rama\n", encoding="utf-8")
    problemas = integridad.buscar_conflictos(tmp_path, [Path(".github")])
    assert any("ci.yml:2" in p for p in problemas)
    assert len(problemas) == 3


def test_detecta_xml_de_proyecto_concatenado(tmp_path: Path):
    props = tmp_path / "VSC#" / "Directory.Build.props"
    props.parent.mkdir(parents=True)
    props.write_text(
        "<Project>\n  <Target Name=\"A\">\n    texto suelto\n  -->\n  </Target>\n</Project>\n",
        encoding="utf-8",
    )
    problemas = integridad.buscar_xml_proyecto_invalido(tmp_path, [Path("VSC#")])
    assert len(problemas) == 1
    assert "Directory.Build.props" in problemas[0]


def test_detecta_does_version_json_duplicado(tmp_path: Path):
    src = tmp_path / integridad.RUTA_SRC
    src.mkdir(parents=True)
    datos = {"version": "2.9.12.3", "motor": "4.7.2", "pck_sha256": "0" * 64, "pck_bytes": 1, "fecha": "2026-12-21"}
    (src / "VERSION.json").write_text(json.dumps(datos), encoding="utf-8")
    extra = src / "VSC#" / "VERSION.json"
    extra.parent.mkdir()
    extra.write_text(json.dumps(datos), encoding="utf-8")
    problemas = integridad.verificar_version(tmp_path)
    assert any("duplicado" in p and "VSC#/VERSION.json" in p for p in problemas)
