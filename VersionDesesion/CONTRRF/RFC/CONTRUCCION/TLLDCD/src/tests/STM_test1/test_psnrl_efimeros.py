"""Pruebas de los pesos neuronales efímeros de PSNRL (regla del dueño 2026-12-30).

Contrato verificado:
  1. Al cerrar la sesión los pesos se vuelcan a RAM (registro en memoria) y se
     intenta VRAM; el intento es honesto: sin backend GPU -> disponible=False.
  2. Se redacta un informe .md en lenguaje natural FUERA de PSNRL.
  3. Solo entonces se vacía PSNRL (los pesos no sobreviven a la sesión).
  4. Si el informe no se puede escribir, NO se borra nada (fail-closed).
  5. El cierre vía BKSVCB.cerrar_sesion_y_subir_ipfs() es efímero para PSNRL
     y sigue sin tocar el ledger (H1).
Suite hermética: todo ocurre en tmp_path con rutas parcheadas.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _sembrar_psnrl(psnrl: Path) -> None:
    """Crea un PSNRL de sesión realista con pesos, refuerzo, memoria y pkl."""
    import numpy as np

    psnrl.mkdir(parents=True, exist_ok=True)
    pesos = np.linspace(-0.2, 0.4, 50, dtype=np.float32)
    np.savez_compressed(psnrl / "psnrl_lucia.npz", pesos=pesos)
    (psnrl / "psnrl_lucia.json").write_text(
        json.dumps({"etiqueta": "psnrl_lucia", "deriva": 0.00075, "neuronas": 50}),
        encoding="utf-8",
    )
    (psnrl / "refuerzo_lucia.json").write_text(
        json.dumps({"etiqueta": "refuerzo_lucia", "deriva": 0.0009, "neuronas": 50}),
        encoding="utf-8",
    )
    (psnrl / "refuerzo_lucia_rf_sl.pkl").write_bytes(b"pickle_simulado_de_rf_sl")
    (psnrl / "memoria_LUCIA_TEST.json").write_text(
        json.dumps(
            {
                "sesion_id": "LUCIA_TEST",
                "turnos": [
                    {"n": 1, "prompt": "hola lucia", "tono": "analitico", "valencia": 0.2},
                    {"n": 2, "prompt": "que tal", "tono": "analitico", "valencia": 0.4},
                ],
            }
        ),
        encoding="utf-8",
    )


def test_activar_y_sesion_activa(tmp_path):
    from STM_CH.STM_herramientas import pesos_efimeros

    psnrl = tmp_path / "PSNRL"
    res = pesos_efimeros.activar_sesion(psnrl_dir=psnrl, sesion_id="LUCIA_TEST", modelo="qwen")
    assert res["ok"] is True
    assert (psnrl / pesos_efimeros.MARCA_SESION).is_file()
    assert pesos_efimeros.sesion_activa(psnrl) is True
    assert pesos_efimeros.sesion_activa(tmp_path / "otro") is False


def test_cerrar_volca_ram_vram_informa_y_borra(tmp_path, monkeypatch):
    from STM_CH.STM_herramientas import pesos_efimeros

    psnrl = tmp_path / "PSNRL"
    _sembrar_psnrl(psnrl)
    monkeypatch.setattr(pesos_efimeros, "psnrl_por_defecto", lambda: psnrl)

    res = pesos_efimeros.cerrar_sesion_efimera(motivo="prueba", sesion_id="LUCIA_TEST")

    assert res["ok"] is True, res
    assert res["archivos"] == 5
    assert res["bytes"] > 0
    assert Path(res["informe"]).is_file()
    assert Path(res["informe"]).parent == tmp_path / "informes_psnrl"

    # RAM: copia retenida en memoria con huella
    assert res["ram"]["ok"] is True
    assert res["ram"]["bytes"] == res["bytes"]
    assert len(res["ram"]["sha256"]) == 64
    ultimo = pesos_efimeros.ultimo_envio_ram()
    assert ultimo is not None and ultimo["clave"].startswith("ram_LUCIA_TEST_")

    # VRAM: honesto (en este entorno sin backend GPU debe decir NO disponible)
    assert res["vram"]["ok"] is False
    assert res["vram"]["disponible"] is False
    assert res["vram"]["motivo"]

    # Informe en lenguaje natural con lo que procesaron las neuronas
    texto = Path(res["informe"]).read_text(encoding="utf-8")
    assert "Que procesaron mis neuronas" in texto
    assert "2 turnos registrados" in texto
    assert "tono dominante fue «analitico»" in texto
    assert "Psnrl" not in texto  # sin nunca; el nombre real va en la tabla
    assert "psnrl_lucia.npz" in texto
    assert "ENRN" in texto and "RF_EN" in texto
    assert "VRAM (memoria de GPU):** NO disponible" in texto
    assert "RAM (memoria del proceso):** si" in texto
    assert "refuerzo_lucia_rf_sl.pkl" in texto
    assert "pickle_simulado_de_rf_sl" not in texto  # no se vuelca el binario

    # PSNRL vacío: los pesos no sobreviven a la sesión
    assert psnrl.is_dir()
    assert list(psnrl.iterdir()) == []
    assert res["eliminados"]


def test_sin_pesos_no_escribe_informe(tmp_path):
    from STM_CH.STM_herramientas import pesos_efimeros

    psnrl = tmp_path / "PSNRL"
    psnrl.mkdir()
    res = pesos_efimeros.cerrar_sesion_efimera(psnrl_dir=psnrl, motivo="prueba")
    assert res["ok"] is True
    assert res["archivos"] == 0
    assert res["informe"] == ""
    assert not (tmp_path / "informes_psnrl").exists()

    res2 = pesos_efimeros.cerrar_sesion_efimera(psnrl_dir=tmp_path / "no_existe")
    assert res2["ok"] is True and res2["archivos"] == 0


def test_vram_con_backend_gpu_simulado(tmp_path, monkeypatch):
    from STM_CH.STM_herramientas import pesos_efimeros

    class _Tensor:
        def __init__(self, n):
            self._n = n

        def to(self, _dispositivo):
            return self

        def numel(self):
            return self._n

    class _Cuda:
        @staticmethod
        def is_available():
            return True

        @staticmethod
        def get_device_name(_indice):
            return "GPU de prueba"

        @staticmethod
        def synchronize():
            return None

    class _Torch:
        uint8 = "uint8"
        cuda = _Cuda

        @staticmethod
        def frombuffer(buffer, dtype=None):
            return _Tensor(len(buffer))

    monkeypatch.setitem(sys.modules, "torch", _Torch())
    psnrl = tmp_path / "PSNRL"
    psnrl.mkdir()
    (psnrl / "pesos.json").write_text(json.dumps({"etiqueta": "x", "neuronas": 50}), encoding="utf-8")

    res = pesos_efimeros.cerrar_sesion_efimera(psnrl_dir=psnrl, motivo="prueba")

    assert res["ok"] is True
    assert res["vram"]["ok"] is True
    assert res["vram"]["disponible"] is True
    assert res["vram"]["backend"] == "torch.cuda"
    assert res["vram"]["dispositivo"] == "GPU de prueba"
    assert res["vram"]["bytes"] == res["bytes"]
    texto = Path(res["informe"]).read_text(encoding="utf-8")
    assert "VRAM (memoria de GPU):** si" in texto
    assert "GPU de prueba" in texto
    assert list(psnrl.iterdir()) == []


def test_informe_fallido_no_borra_nada(tmp_path):
    from STM_CH.STM_herramientas import pesos_efimeros

    psnrl = tmp_path / "PSNRL"
    _sembrar_psnrl(psnrl)
    antes = sorted(p.name for p in psnrl.iterdir())
    informe_bloqueado = tmp_path / "bloqueado"
    informe_bloqueado.write_text("soy un fichero, no una carpeta", encoding="utf-8")

    res = pesos_efimeros.cerrar_sesion_efimera(
        psnrl_dir=psnrl, informes_dir=informe_bloqueado, motivo="prueba"
    )

    assert res["ok"] is False
    assert res["informe"] == ""
    assert res["eliminados"] == []
    assert sorted(p.name for p in psnrl.iterdir()) == antes


def test_informe_en_dirs_explicitos_estilo_celebro(tmp_path):
    """celebro_3D carga el módulo por ruta y pasa sus propios directorios."""
    from STM_CH.STM_herramientas import pesos_efimeros

    psnrl = tmp_path / "appdata" / "lucia" / "PSNRL"
    psnrl.mkdir(parents=True)
    (psnrl / "psnrl_lucia.json").write_text(json.dumps({"etiqueta": "psnrl_lucia"}), encoding="utf-8")
    informes = tmp_path / "appdata" / "lucia" / "informes_psnrl"

    res = pesos_efimeros.cerrar_sesion_efimera(
        psnrl_dir=psnrl,
        informes_dir=informes,
        motivo="desconexion_godot",
        sesion_id="LUCIA_CELEBRO",
        extra={"turnos": 0},
    )

    assert res["ok"] is True
    assert Path(res["informe"]).parent == informes
    assert "desconexion_godot" in Path(res["informe"]).read_text(encoding="utf-8")
    assert list(psnrl.iterdir()) == []


def test_cierre_bksvcb_es_efimero_y_ledger_intacto(tmp_path, monkeypatch):
    """cerrar_sesion_y_subir_ipfs() vacía PSNRL tras el informe y no toca el ledger."""
    from STM_BKCH.stm_bkch1 import BKSVCB as bksvcb_mod
    from STM_BKCH.stm_bkch1.BKSVCB import CelebroBlockchain
    import STM_CH.STM_herramientas.rutas as rutas_ch

    psnrl = tmp_path / "PSNRL"
    psnrl.mkdir()
    monkeypatch.setattr(rutas_ch, "PSNRL_DIR", psnrl)
    ledger_tmp = tmp_path / "blockchain_ledger.json"
    ledger_tmp.write_text('{"cadena": [], "version": "test"}', encoding="utf-8")
    ruta_original = bksvcb_mod.LEDGER_PATH
    bksvcb_mod.LEDGER_PATH = ledger_tmp
    try:
        bks = CelebroBlockchain()
        bks.LEDGER_PATH = ledger_tmp
        res = bks.cerrar_sesion_y_subir_ipfs()
    finally:
        bksvcb_mod.LEDGER_PATH = ruta_original

    assert ledger_tmp.exists(), "el cierre efímero no debe tocar el ledger"
    assert res["ledger_borrado"] is False
    efimero = res["efimero"]
    assert efimero["ok"] is True, efimero
    assert efimero["archivos"] >= 2  # cierre_sesion_blockchain.npz + .json
    ruta_informe = Path(efimero["informe"])
    assert ruta_informe.is_file()
    assert ruta_informe.parent == tmp_path / "informes_psnrl"
    texto = ruta_informe.read_text(encoding="utf-8")
    assert "cierre_sesion_blockchain" in texto
    assert list(psnrl.iterdir()) == [], "PSNRL debe quedar vacío tras el cierre"


def test_orquestador_inicializar_marca_sesion_y_cerrar_vacia_psnrl(tmp_path, monkeypatch):
    """Integración mainLCSTM (F6.2): inicializar_subsistemas() marca la sesión
    PSNRL como activa y cerrar_sistema() vuelca a RAM/VRAM, informa y vacía.

    Hermético: blockchain, P2P, voz y subsistemas SBSTM se sustituyen por stubs;
    PSNRL e informes viven en tmp_path.
    """
    import atexit
    import types

    from STM_CH.STM_herramientas import pesos_efimeros
    from STMGNRL.SistemaGeneral import mainLCSTM

    psnrl = tmp_path / "PSNRL"
    informes = tmp_path / "informes_psnrl"
    monkeypatch.setattr(pesos_efimeros, "psnrl_por_defecto", lambda: psnrl)

    class _FakeBKS:
        cadena = []

        def mostrar_cadena_hashes_terminal(self):
            return None

        def transformar_ledger_a_pesos_neuronales(self):
            return {"total_bloques": 0, "norma_acumulada": 0.0}

        def arrancar_actualizador_red(self):
            return None

        def minar_transacciones_pendientes(self):
            return None

        def cerrar_sesion_y_subir_ipfs(self):
            efimero = pesos_efimeros.cerrar_sesion_efimera(
                psnrl_dir=psnrl,
                informes_dir=informes,
                motivo="cierre_integracion",
                sesion_id="LUCIA_INTEGRACION",
            )
            return {"ipfs_ok": False, "ipfs_error": "stub", "efimero": efimero}

    def _prohibido(*_a, **_k):
        raise AssertionError("no debe pedir confirmacion de vault en la prueba")

    bks = _FakeBKS()
    monkeypatch.setattr(mainLCSTM.GestorEntornoSeguro, "cargar_variables",
                        staticmethod(lambda *_a, **_k: {}))
    monkeypatch.setattr(mainLCSTM, "confirmar_vault_openrouter", _prohibido)
    monkeypatch.setattr(mainLCSTM.sys, "stdin", None)
    monkeypatch.setattr(mainLCSTM, "get_cliente_iafree", None)
    monkeypatch.setattr(mainLCSTM, "EstiloTerminalLucIA", None)
    monkeypatch.setattr(mainLCSTM, "obtener_componentes_blockchain",
                        lambda: (lambda: bks, lambda **_k: None))
    monkeypatch.setattr(mainLCSTM, "obtener_conversor_pesos_blockchain",
                        lambda: types.SimpleNamespace(neuronas=[0.0] * 50))
    monkeypatch.setattr(mainLCSTM, "instanciar_sesion_p2p", lambda: object())
    monkeypatch.setattr(mainLCSTM, "GestorJSONLucIA", None)
    monkeypatch.setattr(mainLCSTM, "GestorHRTLucIA", None)
    monkeypatch.setattr(mainLCSTM, "_MEMORIA_DISPONIBLE", False)
    monkeypatch.setattr(mainLCSTM, "_WATCHDOG_DISPONIBLE", False)
    monkeypatch.setattr(mainLCSTM, "limpiar_rutas_stmch", lambda: {"borrados": 0})
    for modulo in (
        "SBSTM.SistemasLC.STM_SBTM_3.voice_engine",
        "SBSTM.SistemasLC.STM_SBTM_3.subsistema_neural",
        "SBSTM.SistemasLC.STM_SBTM_3.subsistema_evolutivo",
    ):
        monkeypatch.setitem(sys.modules, modulo, None)

    orq = mainLCSTM.OrquestadorSistemaLucIA()
    orq.sesion_id = "LUCIA_INTEGRACION"
    monkeypatch.setattr(orq, "preparar_constructor_automatico", lambda: None)
    monkeypatch.setattr(orq.comunidad, "arrancar_servidor",
                        lambda: {"ok": False, "motivo": "stub"})
    monkeypatch.setattr(orq.comunidad, "parar_servidor", lambda: None, raising=False)

    try:
        assert orq.inicializar_subsistemas() is True
        assert orq.activa is True
        assert pesos_efimeros.sesion_activa(psnrl) is True
        marca = json.loads(
            (psnrl / pesos_efimeros.MARCA_SESION).read_text(encoding="utf-8")
        )
        assert marca["sesion_id"] == "LUCIA_INTEGRACION"

        _sembrar_psnrl(psnrl)

        orq.cerrar_sistema()

        assert list(psnrl.iterdir()) == [], "PSNRL debe quedar vacío tras cerrar_sistema"
        assert pesos_efimeros.sesion_activa(psnrl) is False
        assert orq.servidor_bks is None
        informes_md = list(informes.glob("*.md"))
        assert informes_md, "el cierre debe dejar el informe .md fuera de PSNRL"
        assert "cierre_integracion" in informes_md[0].read_text(encoding="utf-8")
    finally:
        atexit.unregister(orq.cerrar_sistema)
