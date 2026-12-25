"""Clasificador afectivo por lexico para LucIA (SBSTM).

Sin dependencias externas. Salida normalizada en [-1, 1].
Valencia > 0.15 positiva, < -0.15 negativa, resto neutral.
"""
from __future__ import annotations

import importlib.util as _importlib_util
import sys
from pathlib import Path
from typing import Any, Tuple

POSITIVAS = frozenset(
    "alegre feliz contento genial excelente maravilloso amor encanta "
    "gracias bien bueno mejor increible fantastico bravo exito logro "
    "hermoso bonito divertido risa sonrisa esperanza animo"
    .split()
)

NEGATIVAS = frozenset(
    "triste mal malo peor horrible terrible odio enfado rabia miedo "
    "ansiedad preocupado dolor lloro llorar solo soledad cansado "
    "estres frustrado fracaso error problema dificil imposible "
    "odioso decepcion"
    .split()
)

INTENSIFICADORES = frozenset("muy super tan demasiado realmente totalmente".split())
NEGADORES = frozenset("no ni nunca jamas tampoco".split())

_RUTA_BLK10STM3 = (
    Path(__file__).resolve().parents[5]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK10STM3.py"
)
_clave = "_stm_blk10stm3"
_blk10: Any
if _clave in sys.modules:
    _blk10 = sys.modules[_clave]
else:
    _spec = _importlib_util.spec_from_file_location(_clave, _RUTA_BLK10STM3)
    if _spec is None or _spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK10STM3}")
    _blk10 = _importlib_util.module_from_spec(_spec)
    sys.modules[_clave] = _blk10
    _spec.loader.exec_module(_blk10)

_tokens = _blk10._tokens
analizar_emocion = _blk10.analizar_emocion

def modular_prosodia(valencia: float, emocion_base: float = 0.0) -> Tuple[float, str]:
    """Combina la emocion del usuario con la base del sistema.

    Devuelve (emocion_resultante, consejo_de_tono).
    """
    v = max(-1.0, min(1.0, float(valencia)))
    if v < -0.4:
        return round((emocion_base + v * 0.3) / 2.0, 3), "empatico"
    if v > 0.4:
        return round((emocion_base + v * 0.5) / 2.0, 3), "celebratorio"
    return round(emocion_base, 3), "neutral"
