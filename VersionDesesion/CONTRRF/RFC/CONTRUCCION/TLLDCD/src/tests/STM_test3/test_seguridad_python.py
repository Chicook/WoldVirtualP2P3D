"""Pruebas de las subrutinas Python de seguridad (B8)."""
from __future__ import annotations

import inspect
import io
import sys
import zipfile
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from STM_HRTS import seguridad as seg  # noqa: E402


TOKEN = "0123456789abcdef0123456789abcdef"


def test_token_sesion_y_credenciales_fail_closed() -> None:
    assert seg.normalizar_token_sesion(f"  {TOKEN}  ") == TOKEN
    assert seg.normalizar_token_sesion(TOKEN.upper()) is None
    assert seg.normalizar_token_sesion(TOKEN[:-1]) is None
    assert seg.normalizar_token_sesion(None) is None

    assert seg.credencial_coincide(TOKEN, TOKEN) is True
    assert seg.credencial_coincide(TOKEN, TOKEN.upper()) is False
    assert seg.credencial_coincide("", "") is False
    assert seg.credencial_coincide(None, TOKEN) is False
    assert seg.credencial_coincide(TOKEN, None) is False

    generado = seg.nuevo_token_sesion()
    assert len(generado) == 32
    assert seg.es_token_hex(generado)
    assert seg.token_de_url(f"https://par.local/?invitacion={TOKEN}") == TOKEN
    assert seg.token_de_url("https://par.local/?invitacion=" + TOKEN.upper()) is None


def test_comparacion_tiempo_constante() -> None:
    assert seg.comparar_tiempo_constante("abc", "abc") is True
    assert seg.comparar_tiempo_constante(b"abc", b"abc") is True
    assert seg.comparar_tiempo_constante("abc", "abd") is False
    assert seg.comparar_tiempo_constante(None, "abc") is False


def test_rutas_confinadas(tmp_path: Path) -> None:
    base = tmp_path / "raiz"
    base.mkdir()
    dentro = seg.resolver_ruta_entrada(base, "sub/carpeta/fichero.txt")
    assert dentro == (base / "sub" / "carpeta" / "fichero.txt").resolve()
    assert seg.ruta_contenida(base, dentro)

    for mala in ("../fuera.txt", "sub/../../fuera.txt", "/absoluto.txt", "C:\\fuera.txt", "CON"):
        with pytest.raises(ValueError):
            seg.resolver_ruta_entrada(base, mala)
    assert not seg.ruta_contenida(base, tmp_path / "fuera.txt")


def test_urls_http_y_ssrf() -> None:
    assert seg.url_http_valida("https://example.com/ruta")[0] is True
    assert seg.url_http_valida("ftp://example.com")[0] is False
    assert seg.url_http_valida("https://user:pass@example.com")[0] is False
    assert seg.url_http_valida("https://user:pass@example.com", permitir_credenciales=True)[0] is True
    assert seg.url_http_valida("https://example.com/\nX")[0] is False

    assert seg.url_par_permitida("https://example.com") is True
    assert seg.url_par_permitida("http://192.168.1.20:8545") is True
    for mal in (
        "http://localhost:8545",
        "http://127.0.0.1:8545",
        "http://[::1]:8545",
        "http://169.254.169.254/latest/meta-data",
        "https://metadata.google.internal/",
        "https://servicio.internal/",
    ):
        assert seg.url_par_permitida(mal) is False

    assert seg.es_ruta_web_permitida("/api/sesiones") is True
    assert seg.es_ruta_web_permitida("/api/../secreto") is False
    assert seg.es_ruta_web_permitida("/api/%2e%2e/secreto") is False
    assert seg.es_ruta_web_permitida("/api\\secreto") is False


def test_limites_texto_y_json() -> None:
    assert seg.leer_texto_acotado(b"abc", 3) == "abc"
    with pytest.raises(ValueError):
        seg.leer_texto_acotado(b"abc", 2)
    with pytest.raises(ValueError):
        seg.leer_texto_acotado(io.BytesIO(b"1234"), 3)

    assert seg.parsear_json_acotado('{"a": 1}') == {"a": 1}
    with pytest.raises(ValueError):
        seg.parsear_json_acotado('{"a": 1}', max_bytes=3)
    with pytest.raises(ValueError):
        seg.parsear_json_acotado("[" * 17 + "0" + "]" * 17, max_profundidad=16)
    # Los corchetes dentro de una cadena no cuentan como profundidad.
    assert seg.parsear_json_acotado('{"x": "' + "[" * 100 + '"}')["x"].startswith("[")
    assert seg.es_objeto_json({"a": 1}) is True
    assert seg.es_objeto_json([]) is False


def _zip_de(entradas: dict[str, bytes]) -> bytes:
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre, datos in entradas.items():
            zf.writestr(nombre, datos)
    return salida.getvalue()


def test_extraer_zip_seguro(tmp_path: Path) -> None:
    correcto = _zip_de({"carpeta/ok.txt": b"contenido"})
    destino = tmp_path / "destino"
    extraidos = seg.extraer_zip_seguro(correcto, destino)
    assert [ruta.relative_to(destino).as_posix() for ruta in extraidos] == ["carpeta/ok.txt"]
    assert (destino / "carpeta" / "ok.txt").read_bytes() == b"contenido"

    malicioso = _zip_de({"../escape.txt": b"mal"})
    destino_malo = tmp_path / "destino_malo"
    with pytest.raises(ValueError):
        seg.extraer_zip_seguro(malicioso, destino_malo)
    assert not (tmp_path / "escape.txt").exists()


def test_lanzar_proceso_sin_shell() -> None:
    resultado = seg.lanzar_proceso_sin_shell(
        sys.executable, ["-c", "print('hola-seguro')"],
    )
    assert resultado.returncode == 0
    assert b"hola-seguro" in resultado.stdout


def test_stm_def_no_ejecuta_wiper_al_importar_y_procesos_apagados() -> None:
    from STM_HRTS import STM_DEF
    from STM_HRTS.STM_DEF import monitor

    fuente = inspect.getsource(STM_DEF)
    assert callable(STM_DEF.retirar_cargador)
    assert "_retirar_cargador" not in vars(STM_DEF)
    assert "\n_retirar_cargador()\n" not in fuente
    assert "\nretirar_cargador()\n" not in fuente
    assert monitor.procesos_con_c2() == []


def test_cli_de_seguridad_explicito() -> None:
    from STM_HRTS.STM_DEF import seguridad_cli

    parser = seguridad_cli.construir_parser()
    assert parser.parse_args(["retirar-cargador"]).func is seguridad_cli._cmd_retirar_cargador
    for orden in ("vigilar", "servicio", "informe"):
        assert parser.parse_args([orden, "--procesos"]).procesos is True
