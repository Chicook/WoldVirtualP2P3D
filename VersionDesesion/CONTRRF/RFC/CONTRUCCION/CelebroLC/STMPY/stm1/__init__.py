"""
stm1 - Paquete de bloques del subsistema STM.

Este paquete agrupa los 10 modulos BLK1STM1 a BLK10STM1. Cada uno se puede
usar de dos formas:

    # 1. Como parte del paquete (recomendado)
    from stm1 import GestorSubsistemas
    from stm1.BLK8STM1 import MetadatosBytecode

    # 2. Por su nombre de modulo
    import stm1
    stm1.BLK1STM1.CLI()

Que ofrece este `__init__.py`:
  - `__version__`: version del paquete.
  - `MODULOS`: tupla con los 10 nombres de modulo.
  - `listar_modulos()`: devuelve los nombres de los modulos disponibles.
  - Carga perezosa (`__getattr__`): los modulos NO se importan al hacer
    `import stm1`; se importan solo cuando se piden. Asi importar el
    paquete es rapido y no ejecuta nada de los bloques.
  - Atajos directos a la clase principal de cada bloque:
      CLI_BLK1, CLI_BLK2, AplicacionCLI, TablaCompatibilidad,
      GestorSubsistemas, DetectorPlataforma, AnalizadorMarcado,
      MetadatosBytecode, SoporteOSX, ABCMeta, ConsTructorBKPRCN.

Todos los modulos se pueden importar sin efectos secundarios: solo definen
clases y funciones. Las carpetas CNT_<UUID> solo se crean al instanciar
`ConsTructorBKPRCN`.
"""

# ------------------------------------------------------------------ cache pyc
# Los .pyc del proyecto no se guardan en __pycache__ junto al codigo: se
# guardan en ConsTructorBKPRCN/CHPY mientras el programa se ejecuta y se
# borran al terminar (la carpeta queda vacia). Se consigue con
# sys.pycache_prefix, que le dice a Python donde escribir los .pyc.
import atexit as _atexit, shutil as _shutil, sys as _sys
from pathlib import Path as _Path

_BASE = _Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name == "stm1" else _BASE
_CHPY = _RAIZ / "ConsTructorBKPRCN" / "CHPY"
if not getattr(_sys, "_chpy_registrado", False):
    _sys.pycache_prefix = str(_CHPY)
    _CHPY.mkdir(parents=True, exist_ok=True)

    def _limpiar_chpy() -> None:
        """Borra el contenido de CHPY y los __pycache__ del proyecto."""
        for _hijo in list(_CHPY.iterdir()):
            if _hijo.is_dir():
                _shutil.rmtree(_hijo, ignore_errors=True)
            else:
                _hijo.unlink(missing_ok=True)
        for _sobrante in (_RAIZ / "__pycache__", _RAIZ / "stm1" / "__pycache__"):
            _shutil.rmtree(_sobrante, ignore_errors=True)

    _atexit.register(_limpiar_chpy)
    _sys._chpy_registrado = True


# ------------------------------------------------------------------ datos
__version__ = "1.0.0"

# Nombres de los modulos, en orden.
MODULOS: tuple[str, ...] = tuple(f"BLK{i}STM1" for i in range(1, 11))

# Atajos: nombre publico -> (modulo, clase dentro del modulo).
# Se usan en `__getattr__` para cargar la clase solo cuando se pide.
_ATAJOS: dict[str, tuple[str, str]] = {
    "CLI_BLK1": ("BLK1STM1", "CLI"),            # defensa: iocs, escanear, blindar...
    "CLI_BLK2": ("BLK2STM1", "CLI"),            # integridad, cuarentena, control
    "AplicacionCLI": ("BLK3STM1", "AplicacionCLI"),
    "TablaCompatibilidad": ("BLK4STM1", "TablaCompatibilidad"),
    "GestorSubsistemas": ("BLK5STM1", "GestorSubsistemas"),
    "DetectorPlataforma": ("BLK6STM1", "DetectorPlataforma"),
    "AnalizadorMarcado": ("BLK7STM1", "AnalizadorMarcado"),
    "MetadatosBytecode": ("BLK8STM1", "MetadatosBytecode"),
    "SoporteOSX": ("BLK9STM1", "SoporteOSX"),
    "ABCMeta": ("BLK10STM1", "ABCMeta"),
    "ConsTructorBKPRCN": ("BLK10STM1", "ConsTructorBKPRCN"),
}

# Lo que se exporta con `from stm1 import *`.
__all__ = ["__version__", "MODULOS", "listar_modulos", *_ATAJOS, *MODULOS]


# ------------------------------------------------------------------ funciones
def listar_modulos() -> list[str]:
    """Devuelve la lista de nombres de los modulos del paquete."""
    return list(MODULOS)


# ------------------------------------------------------------------ carga perezosa
def __getattr__(nombre: str):
    """Carga bajo demanda un modulo o una clase del paquete.

    Se llama solo cuando el atributo `nombre` no existe ya en el paquete.
      - Si `nombre` es un modulo (BLK1STM1..BLK10STM1), lo importa y lo
        devuelve.
      - Si `nombre` es un atajo de `_ATAJOS`, importa su modulo y devuelve
        la clase indicada.
      - Si no es ninguna de las dos cosas, lanza AttributeError como
        cualquier modulo de Python.
    """
    import importlib

    if nombre in MODULOS:
        # Importa el modulo y lo guarda en el paquete para las proximas veces.
        modulo = importlib.import_module(f".{nombre}", __name__)
        globals()[nombre] = modulo
        return modulo
    if nombre in _ATAJOS:
        modulo_nombre, clase_nombre = _ATAJOS[nombre]
        modulo = importlib.import_module(f".{modulo_nombre}", __name__)
        clase = getattr(modulo, clase_nombre)
        globals()[nombre] = clase
        return clase
    raise AttributeError(f"El modulo 'stm1' no tiene el atributo '{nombre}'")


def __dir__() -> list[str]:
    """Lista los nombres publicos del paquete (para `dir(stm1)` y autocompletar)."""
    return sorted(set(globals()) | set(_ATAJOS) | set(MODULOS))
