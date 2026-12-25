"""Registro extensible de comandos de consola para LucIA (SBSTM).

Sustituye los diccionarios fijos de comandos por un registro
nombre -> funcion con ayuda integrada.
"""
from __future__ import annotations

import importlib.util as _importlib_util
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Final, List, Optional

ComandoFn = Callable[..., Optional[str]]

_REGISTRO: Dict[str, Dict[str, Any]] = {}


_RUTA_BLK9STM3 = (
    Path(__file__).resolve().parents[5]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK9STM3.py"
)
_clave = "_stm_blk9stm3"
_blk9: Any
if _clave in sys.modules:
    _blk9 = sys.modules[_clave]
else:
    _spec = _importlib_util.spec_from_file_location(_clave, _RUTA_BLK9STM3)
    if _spec is None or _spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK9STM3}")
    _blk9 = _importlib_util.module_from_spec(_spec)
    sys.modules[_clave] = _blk9
    _spec.loader.exec_module(_blk9)

# Comparte el registro con BLK9 para que listar y es_comando vean lo mismo.
_REGISTRO = _blk9._REGISTRO
registrar_comando = _blk9.registrar_comando
_buscar_entrada = _blk9._buscar_entrada
despachar = _blk9.despachar


def es_comando(texto: str) -> bool:
    entrada, _, _ = _buscar_entrada(texto)
    return entrada is not None


def listar_comandos() -> List[Dict[str, str]]:
    vistos: Dict[str, str] = {}
    for nombre, entrada in _REGISTRO.items():
        clave = entrada["ayuda"]
        vistos.setdefault(clave, nombre)
    return [
        {"comando": nombre, "ayuda": ayuda}
        for ayuda, nombre in sorted(vistos.items(), key=lambda kv: kv[1])
    ]


def ayuda_texto() -> str:
    lineas = ["Comandos registrados:"]
    for c in listar_comandos():
        lineas.append(f"  {c['comando']:<18} {c['ayuda']}")
    return "\n".join(lineas)


__all__: Final[List[str]] = [
    "registrar_comando",
    "despachar",
    "es_comando",
    "listar_comandos",
    "ayuda_texto",
]
