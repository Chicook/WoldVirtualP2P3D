"""STM_QA: subsistema de calidad preventiva (mitad Python).

Verifica que el catalogo unico se carga, que las reglas de convencion detectan
sus antipatrones (``new HttpClient`` directo, ``catch`` vacio sin documentar,
``async void`` sin ``try``), que la ingesta normaliza los volcados de VS Code y
que la puerta bloquea ante regresiones. Comprueba tambien la paridad con la
mitad C# del subsistema (mismos subcomandos, mismo catalogo).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC_DIR))

from STM_HRTS.STM_QA import __main__ as consola  # noqa: E402
from STM_HRTS.STM_QA import catalogo as mod_catalogo  # noqa: E402
from STM_HRTS.STM_QA import escaneo, ingesta  # noqa: E402
from STM_HRTS.STM_QA.motor import MotorCalidad  # noqa: E402
from STM_HRTS.utils.add_utils import rutas  # noqa: E402


# ------------------------------------------------------------------ catalogo
def test_catalogo_se_carga_y_es_coherente():
    cat = mod_catalogo.get_catalogo()
    assert cat.version
    assert len(cat.reglas) >= 3
    assert len(cat.diagnosticos) >= 20
    ids = [r.id for r in cat.reglas]
    assert len(ids) == len(set(ids)), f"reglas duplicadas: {ids}"
    codigos = [d.codigo for d in cat.diagnosticos]
    assert len(codigos) == len(set(codigos)), f"codigos duplicados: {codigos}"
    for regla in cat.reglas:
        if regla.patron:
            assert cat.patron_compilado(regla.id) is not None


def test_catalogo_es_fuente_unica_de_las_dos_mitades():
    assert mod_catalogo.get_catalogo().ruta == rutas.STM_QA_CATALOGO
    # La mitad C# declara el mismo fichero como catalogo por defecto.
    texto = (rutas.STM_QA_CSHARP / "Catalogo.cs").read_text(encoding="utf-8")
    assert "catalogo.json" in texto


def test_paridad_cli_python_csharp():
    programa = (rutas.STM_QA_CSHARP / "Program.cs").read_text(encoding="utf-8")
    for orden in ("catalogo", "escanear", "ingesta", "puerta", "informe", "estado"):
        assert f'"{orden}"' in programa, f"la consola C# no ofrece '{orden}'"


# ------------------------------------------------------------------- escaneo
def test_escaneo_detecta_httpclient_directo(tmp_path):
    (tmp_path / "Mal.cs").write_text("var cliente = new HttpClient();\n", encoding="utf-8")
    hallazgos = escaneo.escanear_arbol([tmp_path]).hallazgos
    assert [h.id for h in hallazgos] == ["QA-HTTPCLIENTE-DIRECTO"]
    assert hallazgos[0].severidad == "ALTA"
    assert hallazgos[0].preventivo


def test_escaneo_no_delata_la_fabrica_de_httpclient(tmp_path):
    (tmp_path / "HttpClientFactory.cs").write_text(
        "var cliente = new HttpClient();\n", encoding="utf-8"
    )
    assert escaneo.escanear_arbol([tmp_path]).hallazgos == []


def test_catch_vacio_solo_sin_comentario(tmp_path):
    sin_doc = tmp_path / "SinDoc.cs"
    sin_doc.write_text("try { A(); } catch (Exception) { }\n", encoding="utf-8")
    con_doc = tmp_path / "ConDoc.cs"
    con_doc.write_text(
        "try { A(); } catch (Exception) { /* intencional: limpieza best-effort */ }\n",
        encoding="utf-8",
    )
    assert any(h.id == "QA-CATCH-VACIO" for h in escaneo.analizar_fichero(sin_doc))
    assert not any(h.id == "QA-CATCH-VACIO" for h in escaneo.analizar_fichero(con_doc))


def test_async_void_sin_try(tmp_path):
    malo = tmp_path / "Evento.cs"
    malo.write_text("async void OnClick(object s, EventArgs e) { Hacer(); }\n", encoding="utf-8")
    bueno = tmp_path / "EventoOk.cs"
    bueno.write_text(
        "async void OnClick(object s, EventArgs e) { try { Hacer(); } catch { /* intencional: no reentrar */ } }\n",
        encoding="utf-8",
    )
    assert any(h.id == "QA-ASYNC-VOID" for h in escaneo.analizar_fichero(malo))
    assert not any(h.id == "QA-ASYNC-VOID" for h in escaneo.analizar_fichero(bueno))


def test_tunel_fuera_del_motor_unico(tmp_path):
    duplicado = tmp_path / "OtroMotor.cs"
    duplicado.write_text(
        'var args = "-R 80:localhost:8080 nokey@localhost.run";\n',
        encoding="utf-8",
    )
    cloudflare = tmp_path / "OtroCloudflare.cs"
    cloudflare.write_text(
        'info.Arguments = "tunnel --no-autoupdate --url http://127.0.0.1:8080";\n',
        encoding="utf-8",
    )
    for fichero in (duplicado, cloudflare):
        hallazgos = escaneo.analizar_fichero(fichero)
        assert [(h.id, h.severidad) for h in hallazgos] == [("QA-TUNEL-MOTOR-UNICO", "ALTA")]


def test_tunel_no_delata_el_catalogo_unico(tmp_path):
    catalogo_unico = tmp_path / "CatalogoProveedoresTunel.cs"
    catalogo_unico.write_text(
        'const string Args = "tunnel --no-autoupdate --url http://127.0.0.1:{0}";\n'
        'const string Args2 = "-R 80:localhost:{0} nokey@localhost.run";\n',
        encoding="utf-8",
    )
    assert not any(
        h.id == "QA-TUNEL-MOTOR-UNICO" for h in escaneo.analizar_fichero(catalogo_unico)
    )


# ------------------------------------------------- gate de marcadores (PR-B)
def test_marcador_de_conflicto_delata_en_codigo(tmp_path):
    marcador = tmp_path / "Conflicto.cs"
    marcador.write_text(
        "internal sealed class Conflicto\n"
        "<<<<<<< HEAD\n"
        "{\n"
        "=======\n"
        "}\n"
        ">>>>>>> DevTraeIA\n",
        encoding="utf-8",
    )
    hallazgos = escaneo.analizar_fichero(marcador)
    assert [(h.id, h.severidad) for h in hallazgos] == [
        ("QA-MARCADOR-CONFLICTO", "ALTA"),
        ("QA-MARCADOR-CONFLICTO", "ALTA"),
        ("QA-MARCADOR-CONFLICTO", "ALTA"),
    ]
    assert [h.linea for h in hallazgos] == [2, 4, 6]


def test_marcador_de_conflicto_cubre_formatos_no_cs(tmp_path):
    (tmp_path / "red.gd").write_text("<<<<<<< HEAD\nvar x = 1\n", encoding="utf-8")
    (tmp_path / "ci.yml").write_text(">>>>>>> otra-rama\n", encoding="utf-8")
    hallazgos = escaneo.escanear_arbol([tmp_path]).hallazgos
    assert {h.id for h in hallazgos} == {"QA-MARCADOR-CONFLICTO"}
    assert {Path(h.origen).suffix for h in hallazgos} == {".gd", ".yml"}


def test_separador_aislado_no_es_marcador(tmp_path):
    # Los 48 falsos positivos medidos el 2026-12-18 eran cabeceras decorativas
    # '====' de docstrings Python. El patron exige el marcador exacto de Git (7
    # caracteres) con frontera, asi que una linea de 19 '=' NO se delata.
    docstring = tmp_path / "modulo.py"
    docstring.write_text(
        '"""Modulo.\n\n===================\nSeccion\n===================\n"""\n',
        encoding="utf-8",
    )
    assert escaneo.analizar_fichero(docstring) == []


def test_marcador_en_python_se_clasifica_como_info(tmp_path):
    # En .py un marcador real no rompe build: se clasifica (INFO), no bloquea.
    py = tmp_path / "modulo.py"
    py.write_text("<<<<<<< HEAD\nx = 1\n=======\n", encoding="utf-8")
    hallazgos = escaneo.analizar_fichero(py)
    assert {h.id for h in hallazgos} == {"QA-MARCADOR-CONFLICTO-DOC"}
    assert all(h.severidad == "INFO" for h in hallazgos)


def test_marcador_en_documentacion_es_info_y_no_bloquea(tmp_path):
    doc = tmp_path / "NOTAS.md"
    doc.write_text("<<<<<<< HEAD\ntexto\n>>>>>>> otra\n", encoding="utf-8")
    hallazgos = escaneo.analizar_fichero(doc)
    assert {h.id for h in hallazgos} == {"QA-MARCADOR-CONFLICTO-DOC"}
    assert all(h.severidad == "INFO" for h in hallazgos)
    resultado = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert resultado["bloquea"] is False
    assert resultado["puntos"] == 0


def test_puerta_bloquea_con_marcador_en_codigo(tmp_path):
    (tmp_path / "Conflicto.gd").write_text("<<<<<<< HEAD\n", encoding="utf-8")
    resultado = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert resultado["bloquea"] is True
    assert resultado["puntos"] >= 40


# ------------------------------------------- cobertura del inventario (PR-B)
def test_barrido_truncado_marca_incompleto(tmp_path):
    (tmp_path / "a.gd").write_text("var a = 1\n", encoding="utf-8")
    (tmp_path / "b.gd").write_text("var b = 1\n", encoding="utf-8")
    resultado = escaneo.escanear_arbol([tmp_path], limite_ficheros=1)
    assert resultado.incompleto is True
    assert resultado.inventario == 1
    assert resultado.motivos


def test_barrido_completo_no_marca_incompleto(tmp_path):
    (tmp_path / "a.gd").write_text("var a = 1\n", encoding="utf-8")
    resultado = escaneo.escanear_arbol([tmp_path])
    assert resultado.incompleto is False
    assert resultado.motivos == []


def test_puerta_reporta_cobertura_incompleta(tmp_path, monkeypatch):
    # Un barrido truncado NUNCA se presenta como "sin conflictos" (plan §9.3).
    (tmp_path / "Bien.cs").write_text("internal sealed class Bien { }\n", encoding="utf-8")
    original = escaneo.escanear_arbol

    def truncado(raices, catalogo=None, limite_ficheros=escaneo.LIMITE_FICHEROS, solo_reglas=None):
        resultado = original(raices, catalogo, limite_ficheros, solo_reglas)
        resultado.incompleto = True
        resultado.motivos = ["inventario truncado (simulado)"]
        return resultado

    monkeypatch.setattr(escaneo, "escanear_arbol", truncado)
    resultado = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert resultado["incompleto"] is True
    assert resultado["motivos"]


# ----------------------------------------------- alcance del gate (PR-B, --reglas)
def test_escanear_con_solo_reglas_acota_el_barrido(tmp_path):
    # Un marcador (ALTA) y un HttpClient directo (ALTA) conviven; el filtro deja
    # pasar solo la regla seleccionada.
    (tmp_path / "Conflicto.gd").write_text("<<<<<<< HEAD\n", encoding="utf-8")
    (tmp_path / "Red.cs").write_text("var c = new HttpClient();\n", encoding="utf-8")
    todos = escaneo.escanear_arbol([tmp_path]).hallazgos
    assert {h.id for h in todos} == {"QA-MARCADOR-CONFLICTO", "QA-HTTPCLIENTE-DIRECTO"}
    marcadores = escaneo.escanear_arbol(
        [tmp_path], solo_reglas=frozenset({"QA-MARCADOR-CONFLICTO"})
    ).hallazgos
    assert [h.id for h in marcadores] == ["QA-MARCADOR-CONFLICTO"]


def test_puerta_con_solo_reglas_no_arrastra_otra_deuda(tmp_path):
    # Deuda de convencion (HttpClient directo, ALTA) sin marcadores: el gate de
    # marcadores NO debe bloquear por ella (es deuda abierta de otro frente).
    (tmp_path / "Red.cs").write_text("var c = new HttpClient();\n", encoding="utf-8")
    completa = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert completa["bloquea"] is True
    marcadores = MotorCalidad([tmp_path]).puerta(
        [tmp_path], solo_reglas={"QA-MARCADOR-CONFLICTO", "QA-MARCADOR-CONFLICTO-DOC"}
    )
    assert marcadores["bloquea"] is False
    assert marcadores["puntos"] == 0
    assert marcadores["reglas"] == ["QA-MARCADOR-CONFLICTO", "QA-MARCADOR-CONFLICTO-DOC"]


def test_cli_puerta_regla_desconocida_es_error_de_uso(tmp_path, capsys):
    # Un id desconocido NUNCA debe vaciar el gate en silencio (exito por ausencia).
    codigo = consola.main(["puerta", "--rutas", str(tmp_path), "--reglas", "QA-NO-EXISTE"])
    assert codigo == 2
    assert "desconocida" in capsys.readouterr().err


# ------------------------------------------------------------------- ingesta
def test_ingesta_normaliza_severidades_y_catalogos(tmp_path):
    volcado = tmp_path / "diag.json"
    volcado.write_text(
        json.dumps([
            {"resource": "file:///x/Foo.cs", "code": "CS0103", "severity": 8,
             "message": "no existe", "startLineNumber": 12, "startColumn": 3},
            {"code": "IDE0090", "severity": 1, "message": "simplifica"},
            {"code": "ZZ9999", "severity": 4, "message": "raro"},
        ]),
        encoding="utf-8",
    )
    diagnosticos = ingesta.cargar_diagnosticos(volcado)
    assert len(diagnosticos) == 3
    por_codigo = {d.codigo: d for d in diagnosticos}
    assert por_codigo["CS0103"].severidad == "ALTA"
    assert por_codigo["CS0103"].linea == 12
    assert por_codigo["CS0103"].conocido is True
    assert por_codigo["CS0103"].preventivo
    assert por_codigo["IDE0090"].severidad == "INFO"
    assert por_codigo["ZZ9999"].conocido is False
    resumen = ingesta.resumen(diagnosticos)
    assert resumen["total"] == 3
    assert resumen["no_catalogados"] == {"ZZ9999": 1}


# -------------------------------------------------------------------- puerta
def test_puerta_bloquea_ante_convencion_grave(tmp_path):
    (tmp_path / "Mal.cs").write_text("var cliente = new HttpClient();\n", encoding="utf-8")
    resultado = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert resultado["bloquea"] is True
    assert resultado["puntos"] >= 40
    assert resultado["motivos"]


def test_puerta_abierta_en_arbol_limpio(tmp_path):
    (tmp_path / "Bien.cs").write_text("internal sealed class Bien { }\n", encoding="utf-8")
    resultado = MotorCalidad([tmp_path]).puerta([tmp_path])
    assert resultado["bloquea"] is False
    assert resultado["puntos"] == 0
    assert resultado["veredicto"] == "LIMPIO"


# ---------------------------------------------------------------------- CLI
def test_cli_catalogo_json(capsys):
    assert consola.main(["catalogo", "--json"]) == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["version"]
    assert datos["reglas"]
    assert datos["diagnosticos"]


def test_cli_escanear_arbol_limpio(tmp_path, capsys):
    (tmp_path / "Bien.cs").write_text("internal sealed class Bien { }\n", encoding="utf-8")
    assert consola.main(["escanear", "--rutas", str(tmp_path)]) == 0
    assert "0 hallazgos" in capsys.readouterr().out


def test_cli_puerta_abierta(tmp_path, capsys):
    (tmp_path / "Bien.cs").write_text("internal sealed class Bien { }\n", encoding="utf-8")
    assert consola.main(["puerta", "--rutas", str(tmp_path)]) == 0
    assert "ABIERTA" in capsys.readouterr().out


def test_cli_ingesta_volcado(tmp_path, capsys):
    volcado = tmp_path / "diag.json"
    volcado.write_text(
        json.dumps([{"code": "CS0103", "severity": 8, "message": "x"}]),
        encoding="utf-8",
    )
    assert consola.main(["ingesta", str(volcado)]) == 1
    assert "CS0103" in capsys.readouterr().out


def test_cli_orden_desconocida():
    with pytest.raises(SystemExit) as excinfo:
        consola.main(["no-existe"])
    assert excinfo.value.code == 2


# --------------------------------------------------------------------- rutas
def test_rutas_declaran_stm_qa():
    assert rutas.STM_QA_CATALOGO.is_file()
    assert rutas.STM_QA_CSPROJ.is_file()
    nombres = [n for n, _ in rutas.RUTAS_CLAVE]
    assert "catalogo STM_QA" in nombres
    assert "consola STM_QA" in nombres


def test_manifiesto_declara_consola_qa():
    from STM_HRTS.utils.add_utils.registro_hrts import RegistroHRTS

    assert RegistroHRTS().scripts().get("stm-qa") == "STM_HRTS.STM_QA.__main__:main"
