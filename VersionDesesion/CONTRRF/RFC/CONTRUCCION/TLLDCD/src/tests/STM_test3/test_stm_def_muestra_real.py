"""Detección de la muestra histórica real, solo en memoria (B8).

No materializa la muestra en disco. Se conserva la variante DT-06: el texto se
recupera del historial git en tiempo de ejecución y se normaliza la invocación
de node para que dispare el patrón ``drop.node``.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_ESPEC = importlib.util.spec_from_file_location(
    "muestras_stm_def_muestra_real", Path(__file__).with_name("test_stm_def.py"),
)
_modulo = importlib.util.module_from_spec(_ESPEC)
assert _ESPEC.loader is not None
_ESPEC.loader.exec_module(_modulo)
# Se captura antes de que el conftest sustituya la funcion por el IOC sintetico.
_MUESTRA_HISTORICA = _modulo._muestra_historica

from STM_HRTS.STM_DEF import deteccion  # noqa: E402


def test_deteccion_muestra_historica_real_en_memoria() -> None:
    muestra = _MUESTRA_HISTORICA()
    muestra = re.sub(r"(subprocess\.run\(\s*)\n\s*", r"\1", muestra)
    hallazgos = deteccion.analizar_texto(muestra, origen="memoria:muestra_real")
    ids = {h.id for h in hallazgos}
    for esperado in ("c2.ethplorer", "c2.rpc", "c2.gettx", "c2.wallet", "drop.fromhex", "drop.node"):
        assert esperado in ids, f"no se detecto {esperado}"
    assert deteccion.es_comprometido(hallazgos)
