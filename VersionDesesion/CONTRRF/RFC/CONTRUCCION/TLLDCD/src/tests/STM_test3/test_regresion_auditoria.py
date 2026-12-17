from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC_DIR))

from LC_STM.red_neuronal import ENRN  # noqa: E402
from STM_HRTS.empaquetado import cargador_volatil  # noqa: E402


def _zip(entradas: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archivo:
        for nombre, contenido in entradas.items():
            archivo.writestr(nombre, contenido)
    return buffer.getvalue()


def test_enrn_fabrica_resuelve_tipo_registrado():
    class NeuronaPrueba(ENRN.NeuronaEntradaBasica):
        pass

    ENRN.registrar_tipo("prueba-auditoria", NeuronaPrueba)
    try:
        neurona = ENRN.crear_neurona("prueba-auditoria", 3, 2)
        assert isinstance(neurona, NeuronaPrueba)
        assert "prueba-auditoria" in ENRN.listar_tipos()
        assert "basica" in ENRN.listar_tipos()
    finally:
        ENRN._REGISTRO.pop("prueba-auditoria", None)


def test_enrn_rechaza_tipo_desconocido():
    with pytest.raises(ValueError, match="no registrado"):
        ENRN.crear_neurona("tipo-inexistente", 3, 2)


def test_enrn_cascada_forward_y_backward_usan_dimensiones_reales():
    neuronas = [
        ENRN.crear_neurona("basica", 3, 4),
        ENRN.crear_neurona("basica", 4, 2),
    ]
    salida = ENRN.forward_en_cascada(neuronas, np.ones((2, 3)))
    gradiente = ENRN.backward_en_cascada(neuronas, np.ones((2, 2)))
    assert salida.shape == (2, 2)
    assert gradiente.shape == (2, 3)
    assert np.all(np.isfinite(gradiente))


def test_cargador_volatil_limita_configuracion_y_libera_temporal(monkeypatch):
    monkeypatch.setattr(cargador_volatil, "LIMITE_CONFIGURACION", 32)
    datos = _zip({
        "config/cuenta.json": b'{"nombre":"' + b"x" * 64 + b'"}',
        "mundo/wvp3d.pck": b"PCK",
    })
    with pytest.raises(ValueError, match="configuracion excede"):
        cargador_volatil.montar_paquete(datos)
    assert cargador_volatil.dir_temporal() is None
    assert cargador_volatil.config_cuenta() is None


def test_cargador_volatil_monta_paquete_valido():
    assert cargador_volatil.montar_paquete(_zip({
        "config/cuenta.json": b'{"nombre":"vecino"}',
        "config/sesion.yaml": b"token: abc\n",
        "mundo/wvp3d.pck": b"PCK",
    }))
    assert cargador_volatil.config_cuenta() == {"nombre": "vecino"}
    assert cargador_volatil.config_sesion() == {"token": "abc"}
    assert Path(cargador_volatil.ruta_pck()).read_bytes() == b"PCK"
    cargador_volatil.liberar()
