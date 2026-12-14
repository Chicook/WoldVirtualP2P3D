"""Tests unitarios de rechazo estricto de MAX_PAYLOAD en _ServidorNDJSON (MDstm1.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
TLLDCD_SRC = (
    REPO_ROOT
    / "VersionDesesion"
    / "CONTRRF"
    / "RFC"
    / "CONTRUCCION"
    / "TLLDCD"
    / "src"
)
if str(TLLDCD_SRC) not in sys.path:
    sys.path.insert(0, str(TLLDCD_SRC))

from STMGNRL.SistemaGeneral.STMMDL.MDstm1 import Comunidad, _ServidorNDJSON  # noqa: E402


class _FakeConn:
    """Socket en memoria para probar _ServidorNDJSON._atender_cliente sin abrir puertos."""

    def __init__(self, payload: bytes) -> None:
        self._buf = payload
        self._pos = 0
        self.enviado = bytearray()
        self.cerrado = False

    def settimeout(self, _timeout: float) -> None:
        pass

    def recv(self, size: int) -> bytes:
        if self._pos >= len(self._buf):
            return b""
        chunk = self._buf[self._pos : self._pos + size]
        self._pos += len(chunk)
        return chunk

    def sendall(self, data: bytes) -> None:
        self.enviado.extend(data)

    def close(self) -> None:
        self.cerrado = True

    def respuesta_json(self) -> dict:
        return json.loads(self.enviado.decode("utf-8").strip())


def test_ndjson_rechaza_payload_mayor_a_max_payload() -> None:
    """Un mensaje que excede MAX_PAYLOAD debe ser rechazado estrictamente y cerrar la conexión."""
    limite = 256
    srv = _ServidorNDJSON(
        host="127.0.0.1",
        puerto=0,
        despachador=lambda msg: {"ok": True, "eco": msg.get("accion")},
        nombre_hilo="TestNDJSONMaxPayload",
        max_payload=limite,
    )

    # 1. Payload válido dentro del límite -> aceptado
    valido = (json.dumps({"accion": "ping"}) + "\n").encode("utf-8")
    assert len(valido) <= limite
    c_ok = _FakeConn(valido)
    srv._atender_cliente(c_ok, ("127.0.0.1", 10001))  # type: ignore[arg-type]
    assert c_ok.respuesta_json() == {"ok": True, "eco": "ping"}
    assert c_ok.cerrado is True

    # 2. Payload que excede MAX_PAYLOAD (incluso siendo JSON válido) -> rechazado estrictamente
    excesivo = (json.dumps({"accion": "ping", "relleno": "A" * (limite + 50)}) + "\n").encode("utf-8")
    assert len(excesivo) > limite
    c_err = _FakeConn(excesivo)
    srv._atender_cliente(c_err, ("127.0.0.1", 10002))  # type: ignore[arg-type]
    resp_err = c_err.respuesta_json()
    assert resp_err["ok"] is False
    assert "MAX_PAYLOAD" in resp_err["motivo"]
    assert c_err.cerrado is True

    # 3. Cliente posterior sigue siendo atendido normalmente
    c_post = _FakeConn(valido)
    srv._atender_cliente(c_post, ("127.0.0.1", 10003))  # type: ignore[arg-type]
    assert c_post.respuesta_json() == {"ok": True, "eco": "ping"}


def test_comunidad_max_payload_es_64kb() -> None:
    assert Comunidad.MAX_PAYLOAD == 65_536


def test_ndjson_rechaza_stream_sin_newline_que_excede_el_limite() -> None:
    """Vector del review PR #174: el cliente envía bytes sin '\\n' hasta superar
    MAX_PAYLOAD. El servidor debe cortar la lectura, rechazar antes de parsear
    y NO despachar nada."""
    limite = 256
    despachados: list[dict] = []

    def despachador(msg: dict) -> dict:
        despachados.append(msg)
        return {"ok": True}

    srv = _ServidorNDJSON(
        host="127.0.0.1",
        puerto=0,
        despachador=despachador,
        nombre_hilo="TestNDJSONSinNewline",
        max_payload=limite,
    )

    # JSON válido pero sin delimitador y mayor que el límite.
    sin_newline = json.dumps({"accion": "ping", "relleno": "B" * limite}).encode("utf-8")
    assert b"\n" not in sin_newline and len(sin_newline) > limite
    conn = _FakeConn(sin_newline)
    srv._atender_cliente(conn, ("127.0.0.1", 10004))  # type: ignore[arg-type]

    resp = conn.respuesta_json()
    assert resp["ok"] is False
    assert "MAX_PAYLOAD" in resp["motivo"]
    assert conn.cerrado is True
    assert despachados == []


def test_ndjson_payload_excesivo_con_json_valido_no_se_despacha() -> None:
    """Aunque el JSON sea parseable, si excede el límite no llega al despachador."""
    limite = 128
    despachados: list[dict] = []
    srv = _ServidorNDJSON(
        host="127.0.0.1",
        puerto=0,
        despachador=lambda msg: despachados.append(msg) or {"ok": True},
        nombre_hilo="TestNDJSONNoDespacho",
        max_payload=limite,
    )
    excesivo = (json.dumps({"accion": "ping", "relleno": "C" * limite}) + "\n").encode("utf-8")
    conn = _FakeConn(excesivo)
    srv._atender_cliente(conn, ("127.0.0.1", 10005))  # type: ignore[arg-type]
    assert conn.respuesta_json()["ok"] is False
    assert despachados == []
