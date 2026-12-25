"""Accesores SBSTM: RPLC, voz, IAFREE, STYLOS, JSON, HRTS."""
from __future__ import annotations

import logging
import sys
from typing import Any, Dict, Final, List, Optional

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.CMFG.SBSTM")

# ─── INTEGRACIÓN SUBSISTEMA RPLC (Reprocesador Lingüístico-Cognitivo) ──────────
# Los accesores viven en el modulo STM stm3/BLK6STM3.py.
import importlib.util as _importlib_util
from pathlib import Path as _Path
from typing import Any as _Any

_RUTA_BLK6STM3 = (
    _Path(__file__).resolve().parents[5]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK6STM3.py"
)
_clave = "_stm_blk6stm3"
_blk6: _Any
if _clave in sys.modules:
    _blk6 = sys.modules[_clave]
else:
    _spec = _importlib_util.spec_from_file_location(_clave, _RUTA_BLK6STM3)
    if _spec is None or _spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK6STM3}")
    _blk6 = _importlib_util.module_from_spec(_spec)
    sys.modules[_clave] = _blk6
    _spec.loader.exec_module(_blk6)

_ACCESORES = _blk6.AccesoresSBSTM()
obtener_procesador_rplc = _ACCESORES.obtener_procesador_rplc
reprocesar_respuesta_lucia = _ACCESORES.reprocesar_respuesta_lucia
obtener_servicio_iafree = _ACCESORES.obtener_servicio_iafree
obtener_motor_stylos = _ACCESORES.obtener_motor_stylos
obtener_motor_voz = _ACCESORES.obtener_motor_voz

def reproducir_voz_lucia(texto: str, esperar: bool = False, emocion: Optional[float] = None) -> None:
    """Reproduce texto con la voz juvenil oficial de LucIA (es-ES-ElviraNeural)."""
    try:
        from SBSTM.SistemasLC.STM_SBTM_3.voice_engine import speak
        speak(texto, esperar=esperar, emocion=emocion)
    except Exception as _err:
        logger.debug("[SBSTM] Reproduccion de voz omitida: %s", _err)

def cancelar_voz_lucia() -> None:
    """Interrumpe inmediatamente cualquier emision sonora de LucIA."""
    try:
        from SBSTM.SistemasLC.STM_SBTM_3.voice_engine import cancel_speech
        cancel_speech()
    except Exception as _err:
        logger.debug("[SBSTM] Cancelacion de voz omitida: %s", _err)

# ─── PUERTAS A REGISTROS CENTRALIZADOS ─────────────────────────────────────────
class GestorJSONLucIA:
    """Puerta del orquestador al registro central STM_JSON."""
    def __init__(self) -> None:
        try:
            from STM_JSON.STM_LC.registro_json import get_registro
            self.registro = get_registro()
        except Exception:
            self.registro = None

    def config_ia(self) -> Dict[str, Any]:
        try:
            return self.registro.config_ia_local() if self.registro else {}
        except Exception:
            return {}

    def linea_estado(self) -> str:
        if not self.registro:
            return "STM_JSON no disponible"
        try:
            res = self.registro.resumen()
            ok = sum(1 for r in res if r["existe"])
            return f"STM_JSON: {ok}/{len(res)} registrados"
        except Exception:
            return "STM_JSON error"

class GestorHRTLucIA:
    """Puerta del orquestador al manifiesto STM_HRTS/pyproject.toml."""
    def __init__(self) -> None:
        try:
            from STM_HRTS.utils.add_utils.registro_hrts import get_registro_hrts
            self.registro = get_registro_hrts()
        except Exception:
            self.registro = None

    def linea_estado(self) -> str:
        try:
            return self.registro.linea_estado() if self.registro else "STM_HRTS no disponible"
        except Exception:
            return "STM_HRTS error"

# ─── EXPORTACIONES PUBLICAS OFICIALES DEL PAQUETE ────────────────────────────
__all__: Final[List[str]] = [
    # RPLC
    "obtener_procesador_rplc",
    "reprocesar_respuesta_lucia",
    # IAFREE / STYLOS
    "obtener_servicio_iafree",
    "obtener_motor_stylos",
    # VOICE ENGINE
    "obtener_motor_voz",
    "reproducir_voz_lucia",
    "cancelar_voz_lucia",
    # REGISTROS
    "GestorJSONLucIA",
    "GestorHRTLucIA",
]
