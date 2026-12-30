"""Pruebas aisladas del manifiesto y copias de cuarentena STM_DEF."""
from __future__ import annotations

import hashlib
import hmac
import json

import pytest

from STM_HRTS.STM_DEF import cuarentena, integridad, motor


def _aislar_cuarentena(monkeypatch, tmp_path):
    directorio = tmp_path / "cuarentena"
    monkeypatch.setattr(cuarentena, "CUARENTENA_DIR", directorio)
    monkeypatch.setattr(cuarentena, "MANIFIESTO_PATH", directorio / "manifiesto.json")
    clave_fixture = b"fixture-inerte-de-pruebas"
    monkeypatch.setattr(
        integridad,
        "firmar",
        lambda datos: hmac.new(clave_fixture, datos, hashlib.sha256).hexdigest(),
    )
    monkeypatch.setattr(
        integridad,
        "verificar_firma",
        lambda datos, firma: hmac.compare_digest(
            hmac.new(clave_fixture, datos, hashlib.sha256).hexdigest(), firma or ""
        ),
    )
    return directorio


def test_cuarentena_copia_preserva_original_y_verifica_hash(monkeypatch, tmp_path) -> None:
    directorio = _aislar_cuarentena(monkeypatch, tmp_path)
    original = tmp_path / "evidence.txt"
    original.write_bytes(b"fixture de texto inerte")

    registro = cuarentena.poner_en_cuarentena(original, motivo="fixture")

    assert original.read_bytes() == b"fixture de texto inerte"
    assert (directorio / registro["copia"]).read_bytes() == original.read_bytes()
    assert registro["sha256"] == hashlib.sha256(original.read_bytes()).hexdigest()
    estado = cuarentena.verificar()
    assert estado["manifiesto_valido"] is True
    assert estado["intacto"] is True


def test_cuarentena_detecta_copia_modificada(monkeypatch, tmp_path) -> None:
    directorio = _aislar_cuarentena(monkeypatch, tmp_path)
    original = tmp_path / "sample.txt"
    original.write_text("contenido seguro", encoding="utf-8")
    registro = cuarentena.poner_en_cuarentena(original)
    (directorio / registro["copia"]).write_text("alterado", encoding="utf-8")

    estado = cuarentena.verificar()

    assert estado["manifiesto_valido"] is True
    assert estado["intacto"] is False
    assert registro["copia"] in estado["alteradas"]


@pytest.mark.parametrize("contenido", ["{ truncado", "[]", '{"version":1,"registros":[],"firma":"incorrecta"}'])
def test_manifiesto_corrupto_o_con_firma_invalida_falla_cerrado(
    monkeypatch, tmp_path, contenido: str
) -> None:
    _aislar_cuarentena(monkeypatch, tmp_path)
    cuarentena.MANIFIESTO_PATH.parent.mkdir(parents=True, exist_ok=True)
    cuarentena.MANIFIESTO_PATH.write_text(contenido, encoding="utf-8")

    estado = cuarentena.verificar()

    assert estado["manifiesto_valido"] is False
    assert estado["intacto"] is False
    assert cuarentena.MANIFIESTO_PATH.name in estado["alteradas"]


def test_puerta_seguridad_bloquea_manifiesto_de_cuarentena_invalido(
    monkeypatch, tmp_path
) -> None:
    _aislar_cuarentena(monkeypatch, tmp_path)
    cuarentena.MANIFIESTO_PATH.parent.mkdir(parents=True, exist_ok=True)
    cuarentena.MANIFIESTO_PATH.write_text("{ truncado", encoding="utf-8")
    monkeypatch.setattr(motor.deteccion, "escanear_arbol", lambda _raices: [])
    monkeypatch.setattr(integridad, "bloqueos_sello", lambda _ruta: ([], {"intacto": None}))

    resultado = motor.MotorDefensa([tmp_path]).puerta_seguridad()

    assert resultado["bloquea"] is True
    assert "cuarentena alterada o con copias ausentes" in resultado["bloqueos"]


def test_cuarentena_rechaza_muestra_mayor_al_limite_sin_crear_estado(monkeypatch, tmp_path) -> None:
    directorio = _aislar_cuarentena(monkeypatch, tmp_path)
    monkeypatch.setattr(cuarentena, "LIMITE_BYTES", 4)
    original = tmp_path / "large.bin"
    original.write_bytes(b"12345")

    with pytest.raises(ValueError, match="muestra demasiado grande"):
        cuarentena.poner_en_cuarentena(original)

    assert original.exists()
    assert not directorio.exists()
