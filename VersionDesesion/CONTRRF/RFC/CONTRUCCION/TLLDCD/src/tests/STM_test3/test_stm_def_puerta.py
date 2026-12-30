"""Puerta, motor, allowlist e historial de STM_DEF.

Usa las muestras de ``muestras_stm_def.py``. No toca el hosts del sistema ni ejecuta muestras.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_spec = importlib.util.spec_from_file_location(
    "muestras_stm_def", Path(__file__).with_name("muestras_stm_def.py"),
)
_muestras = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_muestras)
MUESTRA_DROPPER = _muestras.MUESTRA_DROPPER
MUESTRA_EN_DISCO = _muestras.MUESTRA_EN_DISCO
CODIGO_LIMPIO = _muestras.CODIGO_LIMPIO
MARCA_SINTETICA = _muestras.MARCA_SINTETICA
_ioc_sintetico = _muestras._ioc_sintetico

from STM_HRTS.STM_DEF import (  # noqa: E402
    cuarentena, deteccion, historial, iocs, integridad,
)
from STM_HRTS.STM_DEF.modelos import ALTA, MEDIA  # noqa: E402
from STM_HRTS.STM_DEF.motor import MotorDefensa  # noqa: E402


@pytest.fixture
def estado(tmp_path, monkeypatch):
    base = tmp_path / "estado"
    monkeypatch.setattr(integridad, "ESTADO_DIR", base)
    monkeypatch.setattr(integridad, "CLAVE_PATH", base / "clave.bin")
    monkeypatch.setattr(integridad, "SELLO_PATH", base / "sello.json")
    return base


@pytest.fixture
def cuarentena_tmp(tmp_path, monkeypatch, estado):
    base = tmp_path / "cuarentena"
    monkeypatch.setattr(cuarentena, "CUARENTENA_DIR", base)
    monkeypatch.setattr(cuarentena, "MANIFIESTO_PATH", base / "manifiesto.json")
    return base


def test_puerta_abierta_con_arbol_limpio(tmp_path, estado, cuarentena_tmp):
    (tmp_path / "sano.py").write_text(CODIGO_LIMPIO, encoding="utf-8")
    resultado = MotorDefensa([tmp_path]).puerta_seguridad()
    assert resultado["bloquea"] is False
    assert resultado["bloqueos"] == []


def test_puerta_bloquea_con_hallazgo_alta(tmp_path, estado, cuarentena_tmp, monkeypatch):
    _ioc_sintetico(monkeypatch)
    (tmp_path / "aviso.py").write_text(MUESTRA_EN_DISCO, encoding="utf-8")
    resultado = MotorDefensa([tmp_path]).puerta_seguridad()
    assert resultado["bloquea"] is True
    assert any("ALTA" in motivo for motivo in resultado["bloqueos"])


def test_puerta_bloquea_si_el_sello_no_cuadra(tmp_path, estado, cuarentena_tmp, monkeypatch):
    vigilado = tmp_path / "critico.py"
    vigilado.write_text("original\n", encoding="utf-8")
    monkeypatch.setattr(integridad, "_objetivos_por_defecto", lambda: [vigilado])
    integridad.guardar_sello(integridad.construir_sello(), integridad.SELLO_PATH)
    motor = MotorDefensa([tmp_path])
    assert motor.puerta_seguridad()["bloquea"] is False
    vigilado.write_text("modificado por un tercero\n", encoding="utf-8")
    resultado = motor.puerta_seguridad()
    assert resultado["bloquea"] is True
    assert any("sello" in motivo for motivo in resultado["bloqueos"])


def test_puerta_bloquea_si_el_sello_tiene_objetivos_ausentes(tmp_path, estado, cuarentena_tmp, monkeypatch):
    vigilado = tmp_path / "critico.py"
    vigilado.write_text("original\n", encoding="utf-8")
    fantasma = tmp_path / "objetivo_que_no_existe.py"
    monkeypatch.setattr(integridad, "_objetivos_por_defecto", lambda: [vigilado, fantasma])
    integridad.guardar_sello(integridad.construir_sello(), integridad.SELLO_PATH)
    resultado = MotorDefensa([tmp_path]).puerta_seguridad()
    assert resultado["bloquea"] is True
    assert any("objetivos ausentes" in motivo for motivo in resultado["bloqueos"])


def test_puerta_bloquea_si_la_cuarentena_esta_alterada(tmp_path, estado, cuarentena_tmp):
    muestra = tmp_path / "nota.py"
    muestra.write_text(CODIGO_LIMPIO, encoding="utf-8")
    registro = cuarentena.poner_en_cuarentena(muestra, motivo="x")
    motor = MotorDefensa([tmp_path])
    assert motor.puerta_seguridad()["bloquea"] is False
    (cuarentena_tmp / registro["copia"]).write_text("alterado\n", encoding="utf-8")
    resultado = motor.puerta_seguridad()
    assert resultado["bloquea"] is True
    assert any("cuarentena" in motivo for motivo in resultado["bloqueos"])


def test_motor_informe_limpio(tmp_path, estado):
    (tmp_path / "sano.py").write_text(CODIGO_LIMPIO, encoding="utf-8")
    informe = MotorDefensa([tmp_path]).informe(escanear=True, vigilar=False)
    assert informe.puntos() == 0
    assert informe.veredicto() == "LIMPIO"


def test_motor_informe_infectado(tmp_path, estado, monkeypatch):
    _ioc_sintetico(monkeypatch)
    (tmp_path / "aviso.py").write_text(MUESTRA_EN_DISCO, encoding="utf-8")
    informe = MotorDefensa([tmp_path]).informe(escanear=True, vigilar=False)
    assert informe.veredicto() == ALTA
    assert informe.resumen["puntos"] > 0


def test_allowlist_ignora_fixtures_y_documentacion():
    permitidas = {p.as_posix() for p in deteccion.rutas_ignoradas()}
    suite = Path(__file__).with_name("muestras_stm_def.py").resolve().as_posix()
    assert suite in permitidas
    assert (SRC_DIR / "STM_DOC" / "Desarrollo" / "README_DESARROLLO.md").as_posix() in permitidas


def test_allowlist_no_tiene_entradas_obsoletas():
    assert deteccion.allowlist_obsoleta() == ()


def test_allowlist_obsoleta_se_denuncia_como_hallazgo(tmp_path, monkeypatch):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "existe.py").write_text(CODIGO_LIMPIO, encoding="utf-8")
    (tmp_path / "lista.txt").write_text("tests/existe.py\ntests/fantasma.py\n", encoding="utf-8")
    monkeypatch.setattr(deteccion, "SRC_DIR", tmp_path)
    monkeypatch.setattr(deteccion, "IGNORADOS_POR_DEFECTO", ())
    monkeypatch.setattr(deteccion, "ALLOWLIST_PATH", tmp_path / "lista.txt")
    assert deteccion.allowlist_obsoleta() == ("tests/fantasma.py",)
    hallazgos = deteccion.hallazgos_allowlist()
    assert [h.id for h in hallazgos] == ["config.allowlist_obsoleta"]
    assert hallazgos[0].severidad == MEDIA
    assert Path(hallazgos[0].origen) == tmp_path / "tests" / "fantasma.py"


def test_allowlist_no_silencia_codigo_ejecutable_fuera_de_tests(tmp_path, monkeypatch):
    monkeypatch.setattr(deteccion, "SRC_DIR", tmp_path)
    monkeypatch.setattr(deteccion, "IGNORADOS_POR_DEFECTO", ("app_principal.py",))
    monkeypatch.setattr(deteccion, "ALLOWLIST_PATH", tmp_path / "no_existe.txt")
    assert deteccion.rutas_ignoradas() == ()


def test_escanear_arbol_respeta_allowlist(tmp_path, monkeypatch):
    _ioc_sintetico(monkeypatch)
    documental = tmp_path / "tests" / "muestra.py"
    documental.parent.mkdir()
    documental.write_text(CODIGO_LIMPIO, encoding="utf-8")
    infectado = tmp_path / "sub" / "malo.py"
    infectado.parent.mkdir()
    infectado.write_text(MUESTRA_EN_DISCO, encoding="utf-8")
    monkeypatch.setattr(deteccion, "SRC_DIR", tmp_path)
    monkeypatch.setattr(deteccion, "IGNORADOS_POR_DEFECTO", ("tests/muestra.py",))
    monkeypatch.setattr(deteccion, "ALLOWLIST_PATH", tmp_path / "no_existe.txt")
    origenes = {h.origen for h in deteccion.escanear_arbol([tmp_path])}
    assert str(infectado) in origenes
    assert str(documental) not in origenes


_GIT = ["-c", "commit.gpgsign=false", "-c", "user.name=stm", "-c", "user.email=stm@test"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *_GIT, *args], check=True, capture_output=True)


def _repo_con(tmp_path: Path, nombre: str, contenido: str) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "commit", "--allow-empty", "-q", "-m", "base")
    (repo / nombre).write_text(contenido, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "cambio")
    return repo


@pytest.mark.skipif(shutil.which("git") is None, reason="git no disponible")
def test_historial_detecta_introduccion(tmp_path, monkeypatch):
    _ioc_sintetico(monkeypatch)
    monkeypatch.setattr(historial, "_SEVERIDAD_TERMINO", {MARCA_SINTETICA: ALTA})
    repo = _repo_con(tmp_path, "transport.py", MUESTRA_EN_DISCO)
    hallazgos = historial.escanear_historial(
        repo=repo, terminos=(MARCA_SINTETICA,), rutas=(),
    )
    assert hallazgos
    assert any(h.severidad == ALTA for h in hallazgos)
    assert all(h.origen.startswith("git:") for h in hallazgos)


@pytest.mark.skipif(shutil.which("git") is None, reason="git no disponible")
def test_historial_limpio(tmp_path):
    repo = _repo_con(tmp_path, "sano.py", CODIGO_LIMPIO)
    assert historial.escanear_historial(repo=repo) == []


def test_historial_sin_repositorio(tmp_path, monkeypatch):
    monkeypatch.setattr(historial, "raiz_git", lambda inicio: None)
    assert historial.escanear_historial(repo=tmp_path) == []


def test_raiz_git_encuentra_el_repositorio_del_taller():
    raiz = historial.raiz_git()
    assert raiz is not None
    assert (raiz / ".git").exists()


def test_iocs_vigila_disparadores_automaticos():
    ids = {p.id for p in iocs.PATRONES}
    assert {"auto.allowautomatic", "auto.runon"} <= ids


def test_deteccion_marca_settings_json_con_auto_tareas(tmp_path):
    ajustes = tmp_path / "settings.json"
    ajustes.write_text('{\n  "task.allowAutomaticTasks": true,\n  "editor.tabSize": 4\n}\n', encoding="utf-8")
    hallazgos = deteccion.analizar_fichero(ajustes)
    assert "auto.allowautomatic" in {h.id for h in hallazgos}
    assert any(h.severidad == ALTA for h in hallazgos)


def test_deteccion_marca_tarea_runon_folderopen(tmp_path):
    tareas = tmp_path / "tasks.json"
    tareas.write_text('{\n  "tasks": [ { "label": "x", "runOn": "folderOpen" } ]\n}\n', encoding="utf-8")
    ids = {h.id for h in deteccion.analizar_fichero(tareas)}
    assert "auto.runon" in ids


def test_deteccion_no_marca_json_de_configuracion_limpio(tmp_path):
    ajustes = tmp_path / "settings.json"
    ajustes.write_text('{\n  "editor.tabSize": 4,\n  "files.eol": "\\n"\n}\n', encoding="utf-8")
    ids = {h.id for h in deteccion.analizar_fichero(ajustes)}
    assert not (ids & {"auto.allowautomatic", "auto.runon"})

