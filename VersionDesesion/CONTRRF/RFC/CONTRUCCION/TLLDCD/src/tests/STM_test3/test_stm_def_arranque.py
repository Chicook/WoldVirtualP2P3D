"""Arranque, vigilancia y firma de release de STM_DEF.

Continua ``test_stm_def.py``. No toca el hosts del sistema ni ejecuta muestras.
"""
from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_spec = importlib.util.spec_from_file_location(
    "muestras_stm_def_arranque", Path(__file__).with_name("test_stm_def.py"),
)
_muestras = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_muestras)
MUESTRA_EN_DISCO = _muestras.MUESTRA_EN_DISCO
CODIGO_LIMPIO = _muestras.CODIGO_LIMPIO
_ioc_sintetico = _muestras._ioc_sintetico

from STM_HRTS.STM_DEF import (  # noqa: E402
    arranque, firma_release, integridad, monitor, servicio,
)
from STM_HRTS.STM_DEF.modelos import ALTA, Alerta, Conexion  # noqa: E402


def _estado(tmp_path, monkeypatch):
    base = tmp_path / "estado"
    monkeypatch.setattr(integridad, "ESTADO_DIR", base)
    monkeypatch.setattr(integridad, "CLAVE_PATH", base / "clave.bin")
    monkeypatch.setattr(integridad, "SELLO_PATH", base / "sello.json")
    return base


def test_arranque_permite_arbol_limpio(tmp_path, monkeypatch):
    _estado(tmp_path, monkeypatch)
    (tmp_path / "sano.py").write_text(CODIGO_LIMPIO, encoding="utf-8")
    resultado = arranque.arranque_seguro([tmp_path])
    assert resultado["permite"] is True
    assert resultado["bloqueos"] == []


def test_arranque_detiene_con_hallazgo_alta(tmp_path, monkeypatch):
    _estado(tmp_path, monkeypatch)
    _ioc_sintetico(monkeypatch)
    (tmp_path / "aviso.py").write_text(MUESTRA_EN_DISCO, encoding="utf-8")
    resultado = arranque.arranque_seguro([tmp_path])
    assert resultado["permite"] is False
    assert any("ALTA" in motivo for motivo in resultado["bloqueos"])
    assert arranque.bloquea([tmp_path]) is True


def test_arranque_detiene_si_el_sello_no_cuadra(tmp_path, monkeypatch):
    _estado(tmp_path, monkeypatch)
    vigilado = tmp_path / "critico.py"
    vigilado.write_text("original\n", encoding="utf-8")
    monkeypatch.setattr(integridad, "_objetivos_por_defecto", lambda: [vigilado])
    integridad.guardar_sello(integridad.construir_sello(), integridad.SELLO_PATH)
    assert arranque.arranque_seguro([tmp_path])["permite"] is True
    vigilado.write_text("modificado por un tercero\n", encoding="utf-8")
    resultado = arranque.arranque_seguro([tmp_path])
    assert resultado["permite"] is False
    assert any("sello" in motivo for motivo in resultado["bloqueos"])


def test_integridad_bloqueos_sello_ausente_no_bloquea(tmp_path, monkeypatch):
    _estado(tmp_path, monkeypatch)
    bloqueos, detalle = integridad.bloqueos_sello(integridad.SELLO_PATH)
    assert bloqueos == []
    assert detalle["intacto"] is None


def _conexion_c2() -> Conexion:
    return Conexion(
        pid=7, proceso="python.exe", ip_remota="51.15.70.7",
        host_remoto="api.ethplorer.io", puerto_remoto=443,
    )


def test_servicio_paso_avisa_por_alerta(monkeypatch):
    avisadas = []
    monkeypatch.setattr(monitor, "revisar", lambda resolver=False: [Alerta(ALTA, "c2", "", _conexion_c2())])
    monkeypatch.setattr(monitor, "procesos_con_c2", lambda: [])
    vigilante = servicio.ServicioVigilancia(callback=avisadas.append)
    alertas = vigilante.paso()
    assert len(alertas) == 1 and len(avisadas) == 1
    assert vigilante.ciclos == 1
    assert vigilante.resumen()["alertas"] == 1


def test_servicio_sin_alertas_esta_limpio(monkeypatch):
    monkeypatch.setattr(monitor, "revisar", lambda resolver=False: [])
    monkeypatch.setattr(monitor, "procesos_con_c2", lambda: [])
    vigilante = servicio.ServicioVigilancia()
    assert vigilante.ejecutar(ciclos=1) == []
    assert vigilante.paso() == []
    assert vigilante.ciclos == 2


def test_servicio_inicia_y_detiene_el_hilo(monkeypatch):
    monkeypatch.setattr(monitor, "revisar", lambda resolver=False: [])
    monkeypatch.setattr(monitor, "procesos_con_c2", lambda: [])
    vigilante = servicio.ServicioVigilancia(intervalo=1.0)
    vigilante.iniciar()
    try:
        assert vigilante.activo is True
    finally:
        vigilante.detener(espera=2.0)
    assert vigilante.activo is False


def test_firma_release_huella_invalida_es_vacia():
    assert firma_release.huella_clave("no-es-base64!!") == ""


def test_firma_release_firma_y_verifica(tmp_path):
    claves = firma_release.generar_claves()
    binario = tmp_path / "visor.exe"
    binario.write_bytes(b"contenido del binario")
    firma = firma_release.firmar_bytes(binario.read_bytes(), claves["privada"])
    resultado = firma_release.verificar_fichero(binario, firma, claves["publica"])
    assert resultado["firma_ok"] is True
    assert resultado["sha256"] == hashlib.sha256(binario.read_bytes()).hexdigest()


def test_firma_release_rechaza_la_manipulacion(tmp_path):
    claves = firma_release.generar_claves()
    binario = tmp_path / "visor.exe"
    binario.write_bytes(b"original")
    firma = firma_release.firmar_bytes(binario.read_bytes(), claves["privada"])
    binario.write_bytes(b"suplantado")
    assert firma_release.verificar_fichero(binario, firma, claves["publica"])["firma_ok"] is False


def test_firma_release_vector_rfc8032(monkeypatch):
    import base64

    monkeypatch.setattr(firma_release, "_ed25519", lambda: (None, None, None))
    semilla = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    publica = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    firma = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    assert firma_release._p_publica(semilla) == publica
    assert base64.b64decode(firma_release.firmar_bytes(b"", base64.b64encode(semilla).decode())) == firma
    assert firma_release.verificar_bytes(
        b"", base64.b64encode(firma).decode(), base64.b64encode(publica).decode()
    ) is True


def test_firma_release_respaldo_puro_sin_cryptography(tmp_path, monkeypatch):
    monkeypatch.setattr(firma_release, "_ed25519", lambda: (None, None, None))
    claves = firma_release.generar_claves()
    binario = tmp_path / "visor.exe"
    binario.write_bytes(b"contenido del binario")
    firma = firma_release.firmar_bytes(binario.read_bytes(), claves["privada"])
    assert firma_release.verificar_fichero(binario, firma, claves["publica"])["firma_ok"] is True
    binario.write_bytes(b"suplantado")
    assert firma_release.verificar_fichero(binario, firma, claves["publica"])["firma_ok"] is False
    assert firma_release.verificar_bytes(b"x", "AA==", "AA==") is False
