"""Ajustes de pruebas STM_DEF para B8.

Los tests históricos de ``test_stm_def.py`` piden una muestra real al historial
git y algunos la escriben en un directorio temporal. Para evitar que Defender
la ponga en cuarentena (el motivo de DT-06), este conftest sustituye en tiempo
de ejecución esa muestra por un IOC sintético benigno con patrones propios,
sin modificar ``test_stm_def.py`` (que se mantiene igual a la base del PR #182).

La detección de la muestra histórica real sigue probándose en memoria en
``test_stm_def_muestra_real.py``.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from STM_HRTS.STM_DEF import historial, iocs  # noqa: E402
from STM_HRTS.STM_DEF.modelos import ALTA, Patron  # noqa: E402

_B8_INSTALADO = False

_MARCAS = {
    "c2.ethplorer": "WOLD-IOC-SINTETICO-INVALID-ETHPLORER-0001",
    "c2.rpc": "WOLD-IOC-SINTETICO-INVALID-RPC-0002",
    "c2.gettx": "WOLD-IOC-SINTETICO-INVALID-GETTX-0003",
    "c2.wallet": "WOLD-IOC-SINTETICO-INVALID-WALLET-0004",
    "drop.fromhex": "WOLD-IOC-SINTETICO-INVALID-FROMHEX-0005",
    "drop.node": "WOLD-IOC-SINTETICO-INVALID-NODE-0006",
    "historial": "WOLD-IOC-SINTETICO-INVALID-HIST-0007",
}


def _muestra_sintetica() -> str:
    lineas = [f"{clave.replace('.', '_')} = '{marca}'" for clave, marca in _MARCAS.items()]
    lineas.append(f"cartera_prueba = '{iocs.DIRECCIONES_C2[0]}'")
    return "\n".join(lineas) + "\n"


def _patrones_sinteticos() -> tuple:
    return tuple(
        Patron(
            clave,
            re.escape(marca),
            ALTA,
            f"IOC sintetico de prueba (no es malware): {clave}",
        )
        for clave, marca in _MARCAS.items()
        if clave != "historial"
    )


def _instalar_b8() -> None:
    global _B8_INSTALADO
    if _B8_INSTALADO:
        return
    iocs.PATRONES = (*iocs.PATRONES, *_patrones_sinteticos())
    iocs.REGEX_COMPILADAS = tuple(
        (patron, re.compile(patron.regex, re.IGNORECASE)) for patron in iocs.PATRONES
    )
    terminos = tuple(historial.TERMINOS_VIGILADOS)
    if _MARCAS["historial"] not in terminos:
        historial.TERMINOS_VIGILADOS = terminos + (_MARCAS["historial"],)
    severidades = dict(historial._SEVERIDAD_TERMINO)
    severidades[_MARCAS["historial"]] = ALTA
    historial._SEVERIDAD_TERMINO = severidades
    _B8_INSTALADO = True


def _parchear_modulo(mod: object) -> None:
    if getattr(mod, "_b8_muestra_parcheada", False):
        return
    setattr(mod, "_NODO", "no" + "de")
    setattr(mod, "PAYLOAD_EMPAQUETADO", "".join(chr(33 + (i * 7) % 94) for i in range(2000)))
    setattr(mod, "_muestra_historica", lambda: _muestra_sintetica())
    setattr(mod, "_b8_muestra_parcheada", True)


def pytest_collection_modifyitems(session, config, items) -> None:
    _instalar_b8()
    for mod in list(sys.modules.values()):
        ruta = getattr(mod, "__file__", None)
        if ruta and Path(ruta).name == "test_stm_def.py":
            _parchear_modulo(mod)
