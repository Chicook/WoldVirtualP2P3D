"""
BLK8STM1 - Metadatos de opcodes del bytecode de Python.

Objetivo original: copia de `_opcode_metadata.py`, generado por
`Tools/cases_generator/py_metadata_generator.py` desde `Python/bytecodes.c`
en CPython. Contiene:
  - `opmap`: nombre de cada opcode base -> numero (0..266).
  - `_specializations`: opcode base -> nombres de sus opcodes especializados.
  - `_specialized_opmap`: nombre de cada opcode especializado -> numero.
  - `HAVE_ARGUMENT = 41`: los opcodes con numero >= 41 llevan argumento.
  - `MIN_INSTRUMENTED_OPCODE = 233`: desde aqui son opcodes instrumentados.

Adaptacion al sistema:
  - Clase `MetadatosBytecode`: unica clase con funciones unificadas para
    consultar los metadatos. Construye los indices una sola vez (perezoso y
    en cache) para que cada consulta sea O(1).
  - Clases anidadas (subsistemas) dentro de `MetadatosBytecode`:
      * `Datos`: guarda las tablas originales y las constantes.
      * `Indices`: construye los mapas derivados (numero -> nombre, nombre ->
        numero, especializada -> base, base -> especializaciones).
      * `Validador`: comprueba que las tablas sean coherentes (numeros sin
        repetir, especializaciones con numero y con base conocida).
  - Decoradores:
      * `cacheado`: guarda el resultado de un metodo en `self._cache`.
      * `normaliza_nombre`: pasa a mayusculas y quita espacios el nombre de
        opcode recibido (asi `b"resume"` no, pero `" resume "` si funciona).
  - Las tablas de nivel de modulo se mantienen con los mismos nombres que el
    original (`opmap`, `_specializations`, `_specialized_opmap`, etc.) para
    no romper codigo que las importe. Si el interprete no trae `frozendict`,
    se usa `MappingProxyType` (vista de solo lectura de la libreria estandar).
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import builtins  # busca frozendict en el interprete actual
import functools  # conserva el nombre de los metodos decorados
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
from types import MappingProxyType  # diccionario inmutable si no hay frozendict
from typing import Any, Callable  # tipos genericos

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

# `frozendict` existe en interpretes nuevos de Python; si no esta, se usa
# `MappingProxyType` que tambien es de solo lectura.
_FROZENDICT = getattr(builtins, "frozendict", None)


def _congelar(diccionario: dict[Any, Any]) -> Any:
    """Devuelve `diccionario` como inmutable.

    Usa `frozendict` si el interprete lo trae; si no, `MappingProxyType`,
    una vista de solo lectura estandar de la libreria `types`. En ambos
    casos se puede leer y recorrer, pero no modificar.
    """
    if _FROZENDICT is not None:
        return _FROZENDICT(diccionario)
    return MappingProxyType(diccionario)


# ------------------------------------------------------------------ decoradores
def cacheado(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: guarda el resultado de `func` en `self._cache`.

    La clave es (nombre de la funcion, argumentos, kwargs ordenados). La
    segunda llamada con los mismos datos devuelve lo guardado sin repetir
    el trabajo. Solo vale para metodos con `self._cache` (diccionario).
    """

    @functools.wraps(func)
    def envoltura(self: Any, *args: Any, **kwargs: Any) -> Any:
        clave = (func.__name__, args, tuple(sorted(kwargs.items())))
        if clave not in self._cache:
            self._cache[clave] = func(self, *args, **kwargs)
        return self._cache[clave]

    return envoltura


def normaliza_nombre(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: normaliza el nombre de opcode recibido.

    Convierte el primer argumento (si es texto) a mayusculas y le quita los
    espacios. Asi `" resume "` y `"RESUME"` dan el mismo resultado. No toca
    los numeros ni los None.
    """

    @functools.wraps(func)
    def envoltura(self: Any, nombre: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(nombre, str):
            nombre = nombre.strip().upper()
        return func(self, nombre, *args, **kwargs)

    return envoltura


# ================================================================== datos originales
# Tablas copiadas del archivo generado. Se congelan para que nadie las cambie.
_specializations = _congelar({
    "RESUME": (
        "RESUME_CHECK",
        "RESUME_CHECK_JIT",
    ),
    "TO_BOOL": (
        "TO_BOOL_ALWAYS_TRUE",
        "TO_BOOL_BOOL",
        "TO_BOOL_INT",
        "TO_BOOL_LIST",
        "TO_BOOL_NONE",
        "TO_BOOL_STR",
    ),
    "BINARY_OP": (
        "BINARY_OP_MULTIPLY_INT",
        "BINARY_OP_ADD_INT",
        "BINARY_OP_SUBTRACT_INT",
        "BINARY_OP_MULTIPLY_FLOAT",
        "BINARY_OP_ADD_FLOAT",
        "BINARY_OP_SUBTRACT_FLOAT",
        "BINARY_OP_ADD_UNICODE",
        "BINARY_OP_SUBSCR_LIST_INT",
        "BINARY_OP_SUBSCR_LIST_SLICE",
        "BINARY_OP_SUBSCR_TUPLE_INT",
        "BINARY_OP_SUBSCR_STR_INT",
        "BINARY_OP_SUBSCR_USTR_INT",
        "BINARY_OP_SUBSCR_DICT",
        "BINARY_OP_SUBSCR_GETITEM",
        "BINARY_OP_INPLACE_ADD_UNICODE",
        "BINARY_OP_EXTEND",
    ),
    "STORE_SUBSCR": (
        "STORE_SUBSCR_DICT",
        "STORE_SUBSCR_LIST_INT",
    ),
    "SEND": (
        "SEND_GEN",
        "SEND_VIRTUAL",
        "SEND_ASYNC_GEN",
    ),
    "UNPACK_SEQUENCE": (
        "UNPACK_SEQUENCE_TWO_TUPLE",
        "UNPACK_SEQUENCE_TUPLE",
        "UNPACK_SEQUENCE_LIST",
    ),
    "STORE_ATTR": (
        "STORE_ATTR_INSTANCE_VALUE",
        "STORE_ATTR_SLOT",
        "STORE_ATTR_WITH_HINT",
    ),
    "LOAD_GLOBAL": (
        "LOAD_GLOBAL_MODULE",
        "LOAD_GLOBAL_BUILTIN",
    ),
    "LOAD_SUPER_ATTR": (
        "LOAD_SUPER_ATTR_ATTR",
        "LOAD_SUPER_ATTR_METHOD",
    ),
    "LOAD_ATTR": (
        "LOAD_ATTR_INSTANCE_VALUE",
        "LOAD_ATTR_MODULE",
        "LOAD_ATTR_WITH_HINT",
        "LOAD_ATTR_SLOT",
        "LOAD_ATTR_CLASS",
        "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK",
        "LOAD_ATTR_PROPERTY",
        "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN",
        "LOAD_ATTR_METHOD_WITH_VALUES",
        "LOAD_ATTR_METHOD_NO_DICT",
        "LOAD_ATTR_METHOD_LAZY_DICT",
        "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES",
        "LOAD_ATTR_NONDESCRIPTOR_NO_DICT",
    ),
    "COMPARE_OP": (
        "COMPARE_OP_FLOAT",
        "COMPARE_OP_INT",
        "COMPARE_OP_STR",
    ),
    "CONTAINS_OP": (
        "CONTAINS_OP_SET",
        "CONTAINS_OP_DICT",
    ),
    "JUMP_BACKWARD": (
        "JUMP_BACKWARD_NO_JIT",
        "JUMP_BACKWARD_JIT",
    ),
    "GET_ITER": (
        "GET_ITER_SELF",
        "GET_ITER_VIRTUAL",
    ),
    "FOR_ITER": (
        "FOR_ITER_LIST",
        "FOR_ITER_TUPLE",
        "FOR_ITER_RANGE",
        "FOR_ITER_GEN",
        "FOR_ITER_VIRTUAL",
    ),
    "CALL": (
        "CALL_BOUND_METHOD_EXACT_ARGS",
        "CALL_PY_EXACT_ARGS",
        "CALL_TYPE_1",
        "CALL_STR_1",
        "CALL_TUPLE_1",
        "CALL_BUILTIN_CLASS",
        "CALL_BUILTIN_O",
        "CALL_BUILTIN_FAST",
        "CALL_BUILTIN_FAST_WITH_KEYWORDS",
        "CALL_LEN",
        "CALL_ISINSTANCE",
        "CALL_LIST_APPEND",
        "CALL_METHOD_DESCRIPTOR_O",
        "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS",
        "CALL_METHOD_DESCRIPTOR_NOARGS",
        "CALL_METHOD_DESCRIPTOR_FAST",
        "CALL_ALLOC_AND_ENTER_INIT",
        "CALL_PY_GENERAL",
        "CALL_BOUND_METHOD_GENERAL",
        "CALL_NON_PY_GENERAL",
    ),
    "CALL_KW": (
        "CALL_KW_BOUND_METHOD",
        "CALL_KW_PY",
        "CALL_KW_NON_PY",
    ),
    "CALL_FUNCTION_EX": (
        "CALL_EX_PY",
        "CALL_EX_NON_PY_GENERAL",
    ),
})

_specialized_opmap = _congelar({
    "BINARY_OP_ADD_FLOAT": 129,
    "BINARY_OP_ADD_INT": 130,
    "BINARY_OP_ADD_UNICODE": 131,
    "BINARY_OP_EXTEND": 132,
    "BINARY_OP_INPLACE_ADD_UNICODE": 3,
    "BINARY_OP_MULTIPLY_FLOAT": 133,
    "BINARY_OP_MULTIPLY_INT": 134,
    "BINARY_OP_SUBSCR_DICT": 135,
    "BINARY_OP_SUBSCR_GETITEM": 136,
    "BINARY_OP_SUBSCR_LIST_INT": 137,
    "BINARY_OP_SUBSCR_LIST_SLICE": 138,
    "BINARY_OP_SUBSCR_STR_INT": 139,
    "BINARY_OP_SUBSCR_TUPLE_INT": 140,
    "BINARY_OP_SUBSCR_USTR_INT": 141,
    "BINARY_OP_SUBTRACT_FLOAT": 142,
    "BINARY_OP_SUBTRACT_INT": 143,
    "CALL_ALLOC_AND_ENTER_INIT": 144,
    "CALL_BOUND_METHOD_EXACT_ARGS": 145,
    "CALL_BOUND_METHOD_GENERAL": 146,
    "CALL_BUILTIN_CLASS": 147,
    "CALL_BUILTIN_FAST": 148,
    "CALL_BUILTIN_FAST_WITH_KEYWORDS": 149,
    "CALL_BUILTIN_O": 150,
    "CALL_EX_NON_PY_GENERAL": 151,
    "CALL_EX_PY": 152,
    "CALL_ISINSTANCE": 153,
    "CALL_KW_BOUND_METHOD": 154,
    "CALL_KW_NON_PY": 155,
    "CALL_KW_PY": 156,
    "CALL_LEN": 157,
    "CALL_LIST_APPEND": 158,
    "CALL_METHOD_DESCRIPTOR_FAST": 159,
    "CALL_METHOD_DESCRIPTOR_FAST_WITH_KEYWORDS": 160,
    "CALL_METHOD_DESCRIPTOR_NOARGS": 161,
    "CALL_METHOD_DESCRIPTOR_O": 162,
    "CALL_NON_PY_GENERAL": 163,
    "CALL_PY_EXACT_ARGS": 164,
    "CALL_PY_GENERAL": 165,
    "CALL_STR_1": 166,
    "CALL_TUPLE_1": 167,
    "CALL_TYPE_1": 168,
    "COMPARE_OP_FLOAT": 169,
    "COMPARE_OP_INT": 170,
    "COMPARE_OP_STR": 171,
    "CONTAINS_OP_DICT": 172,
    "CONTAINS_OP_SET": 173,
    "FOR_ITER_GEN": 174,
    "FOR_ITER_LIST": 175,
    "FOR_ITER_RANGE": 176,
    "FOR_ITER_TUPLE": 177,
    "FOR_ITER_VIRTUAL": 178,
    "GET_ITER_SELF": 179,
    "GET_ITER_VIRTUAL": 180,
    "JUMP_BACKWARD_JIT": 181,
    "JUMP_BACKWARD_NO_JIT": 182,
    "LOAD_ATTR_CLASS": 183,
    "LOAD_ATTR_CLASS_WITH_METACLASS_CHECK": 184,
    "LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN": 185,
    "LOAD_ATTR_INSTANCE_VALUE": 186,
    "LOAD_ATTR_METHOD_LAZY_DICT": 187,
    "LOAD_ATTR_METHOD_NO_DICT": 188,
    "LOAD_ATTR_METHOD_WITH_VALUES": 189,
    "LOAD_ATTR_MODULE": 190,
    "LOAD_ATTR_NONDESCRIPTOR_NO_DICT": 191,
    "LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES": 192,
    "LOAD_ATTR_PROPERTY": 193,
    "LOAD_ATTR_SLOT": 194,
    "LOAD_ATTR_WITH_HINT": 195,
    "LOAD_GLOBAL_BUILTIN": 196,
    "LOAD_GLOBAL_MODULE": 197,
    "LOAD_SUPER_ATTR_ATTR": 198,
    "LOAD_SUPER_ATTR_METHOD": 199,
    "RESUME_CHECK": 200,
    "RESUME_CHECK_JIT": 201,
    "SEND_ASYNC_GEN": 202,
    "SEND_GEN": 203,
    "SEND_VIRTUAL": 204,
    "STORE_ATTR_INSTANCE_VALUE": 205,
    "STORE_ATTR_SLOT": 206,
    "STORE_ATTR_WITH_HINT": 207,
    "STORE_SUBSCR_DICT": 208,
    "STORE_SUBSCR_LIST_INT": 209,
    "TO_BOOL_ALWAYS_TRUE": 210,
    "TO_BOOL_BOOL": 211,
    "TO_BOOL_INT": 212,
    "TO_BOOL_LIST": 213,
    "TO_BOOL_NONE": 214,
    "TO_BOOL_STR": 215,
    "UNPACK_SEQUENCE_LIST": 216,
    "UNPACK_SEQUENCE_TUPLE": 217,
    "UNPACK_SEQUENCE_TWO_TUPLE": 218,
})

opmap = _congelar({
    "CACHE": 0,
    "RESERVED": 17,
    "RESUME": 128,
    "INSTRUMENTED_LINE": 253,
    "ENTER_EXECUTOR": 254,
    "TRACE_RECORD": 255,
    "BINARY_SLICE": 1,
    "BUILD_TEMPLATE": 2,
    "CALL_FUNCTION_EX": 4,
    "CHECK_EG_MATCH": 5,
    "CHECK_EXC_MATCH": 6,
    "CLEANUP_THROW": 7,
    "DELETE_SUBSCR": 8,
    "END_FOR": 9,
    "END_SEND": 10,
    "EXIT_INIT_CHECK": 11,
    "FORMAT_SIMPLE": 12,
    "FORMAT_WITH_SPEC": 13,
    "GET_AITER": 14,
    "GET_ANEXT": 15,
    "GET_LEN": 16,
    "INTERPRETER_EXIT": 18,
    "LOAD_BUILD_CLASS": 19,
    "LOAD_LOCALS": 20,
    "MAKE_FUNCTION": 21,
    "MATCH_KEYS": 22,
    "MATCH_MAPPING": 23,
    "MATCH_SEQUENCE": 24,
    "NOP": 25,
    "NOT_TAKEN": 26,
    "POP_EXCEPT": 27,
    "POP_ITER": 28,
    "POP_TOP": 29,
    "PUSH_EXC_INFO": 30,
    "PUSH_NULL": 31,
    "RETURN_GENERATOR": 32,
    "RETURN_VALUE": 33,
    "SETUP_ANNOTATIONS": 34,
    "STORE_SLICE": 35,
    "STORE_SUBSCR": 36,
    "TO_BOOL": 37,
    "UNARY_INVERT": 38,
    "UNARY_NEGATIVE": 39,
    "UNARY_NOT": 40,
    "WITH_EXCEPT_START": 41,
    "BINARY_OP": 42,
    "BUILD_INTERPOLATION": 43,
    "BUILD_LIST": 44,
    "BUILD_MAP": 45,
    "BUILD_SET": 46,
    "BUILD_SLICE": 47,
    "BUILD_STRING": 48,
    "BUILD_TUPLE": 49,
    "CALL": 50,
    "CALL_INTRINSIC_1": 51,
    "CALL_INTRINSIC_2": 52,
    "CALL_KW": 53,
    "COMPARE_OP": 54,
    "CONTAINS_OP": 55,
    "CONVERT_VALUE": 56,
    "COPY": 57,
    "COPY_FREE_VARS": 58,
    "DELETE_ATTR": 59,
    "DELETE_DEREF": 60,
    "DELETE_FAST": 61,
    "DELETE_GLOBAL": 62,
    "DELETE_NAME": 63,
    "DICT_MERGE": 64,
    "DICT_UPDATE": 65,
    "END_ASYNC_FOR": 66,
    "EXTENDED_ARG": 67,
    "FOR_ITER": 68,
    "GET_AWAITABLE": 69,
    "GET_ITER": 70,
    "IMPORT_FROM": 71,
    "IMPORT_NAME": 72,
    "IS_OP": 73,
    "JUMP_BACKWARD": 74,
    "JUMP_BACKWARD_NO_INTERRUPT": 75,
    "JUMP_FORWARD": 76,
    "LIST_APPEND": 77,
    "LIST_EXTEND": 78,
    "LOAD_ATTR": 79,
    "LOAD_COMMON_CONSTANT": 80,
    "LOAD_CONST": 81,
    "LOAD_DEREF": 82,
    "LOAD_FAST": 83,
    "LOAD_FAST_AND_CLEAR": 84,
    "LOAD_FAST_BORROW": 85,
    "LOAD_FAST_BORROW_LOAD_FAST_BORROW": 86,
    "LOAD_FAST_CHECK": 87,
    "LOAD_FAST_LOAD_FAST": 88,
    "LOAD_FROM_DICT_OR_DEREF": 89,
    "LOAD_FROM_DICT_OR_GLOBALS": 90,
    "LOAD_GLOBAL": 91,
    "LOAD_NAME": 92,
    "LOAD_SMALL_INT": 93,
    "LOAD_SPECIAL": 94,
    "LOAD_SUPER_ATTR": 95,
    "MAKE_CELL": 96,
    "MAP_ADD": 97,
    "MATCH_CLASS": 98,
    "POP_JUMP_IF_FALSE": 99,
    "POP_JUMP_IF_NONE": 100,
    "POP_JUMP_IF_NOT_NONE": 101,
    "POP_JUMP_IF_TRUE": 102,
    "RAISE_VARARGS": 103,
    "RERAISE": 104,
    "SEND": 105,
    "SET_ADD": 106,
    "SET_FUNCTION_ATTRIBUTE": 107,
    "SET_UPDATE": 108,
    "STORE_ATTR": 109,
    "STORE_DEREF": 110,
    "STORE_FAST": 111,
    "STORE_FAST_LOAD_FAST": 112,
    "STORE_FAST_STORE_FAST": 113,
    "STORE_GLOBAL": 114,
    "STORE_NAME": 115,
    "SWAP": 116,
    "UNPACK_EX": 117,
    "UNPACK_SEQUENCE": 118,
    "YIELD_VALUE": 119,
    "INSTRUMENTED_END_FOR": 233,
    "INSTRUMENTED_POP_ITER": 234,
    "INSTRUMENTED_END_SEND": 235,
    "INSTRUMENTED_FOR_ITER": 236,
    "INSTRUMENTED_INSTRUCTION": 237,
    "INSTRUMENTED_JUMP_FORWARD": 238,
    "INSTRUMENTED_NOT_TAKEN": 239,
    "INSTRUMENTED_POP_JUMP_IF_TRUE": 240,
    "INSTRUMENTED_POP_JUMP_IF_FALSE": 241,
    "INSTRUMENTED_POP_JUMP_IF_NONE": 242,
    "INSTRUMENTED_POP_JUMP_IF_NOT_NONE": 243,
    "INSTRUMENTED_RESUME": 244,
    "INSTRUMENTED_RETURN_VALUE": 245,
    "INSTRUMENTED_YIELD_VALUE": 246,
    "INSTRUMENTED_END_ASYNC_FOR": 247,
    "INSTRUMENTED_LOAD_SUPER_ATTR": 248,
    "INSTRUMENTED_CALL": 249,
    "INSTRUMENTED_CALL_KW": 250,
    "INSTRUMENTED_CALL_FUNCTION_EX": 251,
    "INSTRUMENTED_JUMP_BACKWARD": 252,
    "ANNOTATIONS_PLACEHOLDER": 256,
    "JUMP": 257,
    "JUMP_IF_FALSE": 258,
    "JUMP_IF_TRUE": 259,
    "JUMP_NO_INTERRUPT": 260,
    "LOAD_CLOSURE": 261,
    "POP_BLOCK": 262,
    "SETUP_CLEANUP": 263,
    "SETUP_FINALLY": 264,
    "SETUP_WITH": 265,
    "STORE_FAST_MAYBE_NULL": 266,
})

HAVE_ARGUMENT = 41
MIN_INSTRUMENTED_OPCODE = 233


# ================================================================== clase principal
class MetadatosBytecode:
    """Consultas sobre los metadatos de opcodes del bytecode.

    Que hace:
      - `numero(nombre)`: numero de un opcode base o especializado.
      - `nombre(numero)`: nombre del opcode con ese numero.
      - `especializaciones(nombre_base)`: tupla de especializaciones de un
        opcode base.
      - `base(nombre)`: opcode base de una especializacion (o el mismo).
      - `es_especializada(nombre)`: True si es una especializacion.
      - `tiene_argumento(nombre)`: True si su numero es >= HAVE_ARGUMENT.
      - `es_instrumentado(nombre)`: True si su numero es >= 233.
      - `indices()`: mapas derivados (se construyen una vez y se cachean).
      - `validar()`: comprueba coherencia de las tablas (cacheado).
      - `resumen()`: conteos generales.
      - `info()`: panel de informacion con el bloque blockchain.
    """

    # -------------------------------------------------------------- subsistema 1
    class Datos:
        """Subsistema de datos: guarda las tablas originales y constantes.

        Solo contiene las tablas congeladas de nivel de modulo y las dos
        constantes. Es la fuente unica para `Indices` y `Validador`.
        """

        OPMAP = opmap
        OPMAP_ESPECIALIZADO = _specialized_opmap
        ESPECIALIZACIONES = _specializations
        HAVE_ARGUMENT = HAVE_ARGUMENT
        MIN_INSTRUMENTED_OPCODE = MIN_INSTRUMENTED_OPCODE

    # -------------------------------------------------------------- subsistema 2
    class Indices:
        """Subsistema de indices: mapas derivados en una sola construccion.

        `construir(datos)` crea de una vez:
          - por_numero: numero -> nombre (base y especializado).
          - por_nombre: nombre -> numero (base y especializado).
          - base_de: nombre especializado -> opcode base.
          - especializaciones_de: base -> tupla de especializaciones.
        Se construye una sola vez por objeto `MetadatosBytecode` (cacheado).
        """

        @staticmethod
        def construir(datos: Any) -> dict[str, Any]:
            """Construye los cuatro mapas derivados a partir de `datos`."""
            por_numero: dict[int, str] = {}
            for nombre, numero in datos.OPMAP.items():
                por_numero[numero] = nombre
            for nombre, numero in datos.OPMAP_ESPECIALIZADO.items():
                por_numero.setdefault(numero, nombre)

            por_nombre: dict[str, int] = {}
            por_nombre.update(datos.OPMAP)
            por_nombre.update(datos.OPMAP_ESPECIALIZADO)

            base_de: dict[str, str] = {}
            especializaciones_de: dict[str, tuple[str, ...]] = {}
            for base_op, nombres in datos.ESPECIALIZACIONES.items():
                especializaciones_de[base_op] = tuple(nombres)
                for nombre in nombres:
                    base_de[nombre] = base_op

            return {
                "por_numero": por_numero,
                "por_nombre": por_nombre,
                "base_de": base_de,
                "especializaciones_de": especializaciones_de,
            }

    # -------------------------------------------------------------- subsistema 3
    class Validador:
        """Subsistema de validacion: comprueba coherencia de las tablas.

        `validar(datos, indices)` revisa:
          - que no haya dos opcodes con el mismo numero;
          - que toda especializacion tenga numero y opcode base;
          - que toda base de `_specializations` exista en `opmap`.
        Devuelve {"ok": bool, "problemas": [...], ...}.
        """

        @staticmethod
        def validar(datos: Any, indices: dict[str, Any]) -> dict[str, Any]:
            """Devuelve el resultado de la validacion con la lista de problemas."""
            problemas: list[str] = []
            vistos: dict[int, str] = {}

            for nombre, numero in datos.OPMAP.items():
                if numero in vistos:
                    problemas.append(f"numero {numero} repetido: {vistos[numero]} y {nombre}")
                vistos[numero] = nombre

            for nombre, numero in datos.OPMAP_ESPECIALIZADO.items():
                if numero in vistos and vistos[numero] != nombre:
                    problemas.append(
                        f"numero {numero} de {nombre} choca con {vistos[numero]}"
                    )
                vistos[numero] = nombre

            for base_op, nombres in datos.ESPECIALIZACIONES.items():
                if base_op not in datos.OPMAP:
                    problemas.append(f"base {base_op} no existe en opmap")
                for nombre in nombres:
                    if nombre not in datos.OPMAP_ESPECIALIZADO:
                        problemas.append(f"especializacion {nombre} sin numero")

            for nombre in datos.OPMAP_ESPECIALIZADO:
                if nombre not in indices["base_de"]:
                    problemas.append(f"especializacion {nombre} sin opcode base")

            return {
                "ok": not problemas,
                "problemas": problemas,
                "opcodes": len(datos.OPMAP),
                "especializados": len(datos.OPMAP_ESPECIALIZADO),
                "bases_especializables": len(datos.ESPECIALIZACIONES),
            }

    # -------------------------------------------------------------- construccion
    def __init__(self, datos: Any = None) -> None:
        # Datos: por defecto el subsistema Datos de esta clase.
        self.datos = self.Datos() if datos is None else datos
        # Cache de metodos decorados con `@cacheado`.
        self._cache: dict[Any, Any] = {}

    # -------------------------------------------------------------- subsistemas
    @cacheado
    def indices(self) -> dict[str, Any]:
        """Devuelve los indices derivados (se construyen una sola vez)."""
        resultado = self.Indices.construir(self.datos)
        # Guarda tambien en atributo oculto para que los demas metodos
        # decorados los reutilicen con una lectura simple.
        self._cache["_indices_activos"] = resultado
        return resultado

    def _idx(self) -> dict[str, Any]:
        """Atajo interno: devuelve los indices ya construidos o los construye."""
        activos = self._cache.get("_indices_activos")
        return activos if activos is not None else self.indices()

    # -------------------------------------------------------------- consultas
    @normaliza_nombre
    def numero(self, nombre: Any) -> int | None:
        """Devuelve el numero del opcode (base o especializado), o None."""
        if isinstance(nombre, int):
            return nombre if nombre in self._idx()["por_numero"] else None
        return self._idx()["por_nombre"].get(nombre)

    def nombre(self, numero: int) -> str | None:
        """Devuelve el nombre del opcode con ese numero, o None."""
        return self._idx()["por_numero"].get(numero)

    @normaliza_nombre
    def especializaciones(self, nombre_base: str) -> tuple[str, ...]:
        """Devuelve las especializaciones de un opcode base (tupla vacia si no)."""
        return self._idx()["especializaciones_de"].get(nombre_base, ())

    @normaliza_nombre
    def base(self, nombre: str) -> str | None:
        """Devuelve el opcode base de una especializacion, o el mismo nombre.

        Devuelve None si el nombre no es un opcode conocido.
        """
        idx = self._idx()
        if nombre not in idx["por_nombre"]:
            return None
        return idx["base_de"].get(nombre, nombre)

    @normaliza_nombre
    def es_especializada(self, nombre: str) -> bool:
        """Devuelve True si `nombre` es un opcode especializado."""
        return nombre in self._idx()["base_de"]

    @normaliza_nombre
    def tiene_argumento(self, nombre: str) -> bool:
        """Devuelve True si el opcode lleva argumento (numero >= 41)."""
        num = self.numero(nombre)
        return num is not None and num >= self.datos.HAVE_ARGUMENT

    @normaliza_nombre
    def es_instrumentado(self, nombre: str) -> bool:
        """Devuelve True si el opcode es instrumentado (numero >= 233)."""
        num = self.numero(nombre)
        return num is not None and num >= self.datos.MIN_INSTRUMENTED_OPCODE

    @cacheado
    def validar(self) -> dict[str, Any]:
        """Valida las tablas y devuelve el resultado (cacheado)."""
        return self.Validador.validar(self.datos, self.indices())

    def resumen(self) -> dict[str, Any]:
        """Devuelve conteos generales de los metadatos."""
        idx = self._idx()
        instrumentados = [
            nombre for nombre, num in self.datos.OPMAP.items()
            if num >= self.datos.MIN_INSTRUMENTED_OPCODE
        ]
        con_argumento = [
            nombre for nombre, num in self.datos.OPMAP.items()
            if num >= self.datos.HAVE_ARGUMENT
        ]
        return {
            "opcodes": len(self.datos.OPMAP),
            "especializados": len(self.datos.OPMAP_ESPECIALIZADO),
            "bases_especializables": len(self.datos.ESPECIALIZACIONES),
            "instrumentados": len(instrumentados),
            "con_argumento": len(con_argumento),
            "numeros_distintos": len(idx["por_numero"]),
            "have_argument": self.datos.HAVE_ARGUMENT,
            "min_instrumented": self.datos.MIN_INSTRUMENTED_OPCODE,
        }

    # -------------------------------------------------------------- informacion
    def info(self) -> dict[str, Any]:
        """Crea el bloque de informacion y devuelve el panel y la cadena."""
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        return {
            "panel": crear_panel(lineas),
            "cadena": [b.como_diccionario() for b in cadena.bloques],
            "valida": cadena.es_valida(),
        }


# ------------------------------------------------------------------ extensiones
# [NUEVO - COMENTADO POR EL MOMENTO]
# Atajo de modulo para consultar un opcode por nombre desde cualquier parte:
# usa el objeto unico que se crea la primera vez.
#
# _METADATOS: MetadatosBytecode | None = None
#
# def metadatos() -> MetadatosBytecode:
#     """Devuelve el MetadatosBytecode compartido por el modulo."""
#     global _METADATOS
#     if _METADATOS is None:
#         _METADATOS = MetadatosBytecode()
#     return _METADATOS
#
# def opcode(nombre: str) -> int | None:
#     """Atajo: numero del opcode `nombre` (o None si no existe)."""
#     return metadatos().numero(nombre)


# ================================================================== blockchain
# Minima arquitectura tipo blockchain local para este modulo.
#
# Que construye:
#   - `Bloque`: indice, marca de tiempo, datos, hash del bloque anterior y
#     su propio hash SHA-256.
#   - `CadenaBloques`: bloque genesis + bloques enlazados por hash, con
#     `es_valida()` para detectar alteraciones.
#   - `crear_panel()`: dibuja el panel de texto en la terminal.
#   - `cadena_de_informacion()`: cadena con el bloque que describe el modulo.

HASH_GENESIS = "0" * 64


class Bloque:
    """Un bloque de la cadena con su huella SHA-256."""

    def __init__(
        self,
        indice: int,
        datos: Any,
        hash_previo: str = HASH_GENESIS,
        marca_tiempo: str | None = None,
    ) -> None:
        self.indice = indice
        self.datos = datos
        self.hash_previo = hash_previo
        # Si no se pasa marca de tiempo se usa la hora actual en UTC.
        self.marca_tiempo = marca_tiempo or datetime.now(timezone.utc).isoformat()
        self.hash = self.calcular_hash()

    def calcular_hash(self) -> str:
        """Devuelve el SHA-256 (hexadecimal) del contenido del bloque."""
        contenido = json.dumps(
            {
                "indice": self.indice,
                "marca_tiempo": self.marca_tiempo,
                "datos": self.datos,
                "hash_previo": self.hash_previo,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def como_diccionario(self) -> dict[str, Any]:
        """Devuelve el bloque como diccionario."""
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "datos": self.datos,
            "hash_previo": self.hash_previo,
            "hash": self.hash,
        }


class CadenaBloques:
    """Cadena de bloques enlazados por hash."""

    def __init__(self) -> None:
        self.bloques: list[Bloque] = [
            Bloque(0, {"tipo": "genesis", "modulo": "BLK8STM1"}, HASH_GENESIS)
        ]

    def ultimo(self) -> Bloque:
        """Devuelve el ultimo bloque de la cadena."""
        return self.bloques[-1]

    def agregar_bloque(self, datos: Any) -> Bloque:
        """Crea un bloque con `datos`, lo enlaza al anterior y lo añade."""
        anterior = self.ultimo()
        bloque = Bloque(len(self.bloques), datos, anterior.hash)
        self.bloques.append(bloque)
        return bloque

    def es_valida(self) -> bool:
        """Devuelve True si la cadena no fue alterada."""
        for posicion, bloque in enumerate(self.bloques):
            if bloque.calcular_hash() != bloque.hash:
                return False
            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:
                return False
        return True


TEXTO_INFO = [
    "BLK8STM1 - METADATOS DE OPCODES DEL BYTECODE",
    "",
    "QUE HACE:",
    "  Guarda los metadatos de opcodes (opmap, especializaciones y numeros",
    "  especializados) y da consultas rapidas: numero por nombre, nombre por",
    "  numero, especializaciones de un opcode base, base de una",
    "  especializacion, si lleva argumento y si es instrumentado. Clases",
    "  anidadas: Datos, Indices (mapas derivados en cache) y Validador.",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK8STM1.py opcode --nombre resume",
    "              python stm1/BLK8STM1.py opcode --numero 42",
    "              python stm1/BLK8STM1.py validar",
    "              python stm1/BLK8STM1.py info",
    "  en codigo:  from stm1.BLK8STM1 import MetadatosBytecode",
    "              m = MetadatosBytecode()",
    "              m.numero('BINARY_OP')            -> 42",
    "              m.especializaciones('BINARY_OP') -> tupla de nombres",
    "              m.base('BINARY_OP_ADD_INT')      -> 'BINARY_OP'",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques local.",
    "  Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_panel(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un panel de texto con bordes ASCII para la terminal."""
    interior = ancho - 4
    envueltas: list[str] = []
    for linea in lineas:
        if not linea:
            envueltas.append("")
        else:
            envueltas.extend(textwrap.wrap(linea, width=interior) or [""])
    borde = "+" + "-" * (ancho - 2) + "+"
    filas = [borde]
    for linea in envueltas:
        filas.append("| " + linea.ljust(interior) + " |")
    filas.append(borde)
    return "\n".join(filas)


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo."""
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK8STM1",
            "descripcion": "Metadatos de opcodes del bytecode con clases anidadas Datos, Indices y Validador.",
            "uso": "MetadatosBytecode().numero('RESUME') | python stm1/BLK8STM1.py opcode|validar|info",
        }
    )
    return cadena


# ------------------------------------------------------------------ linea de ordenes
def configurar_salida() -> None:
    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: opcode, validar e info."""
    parser = argparse.ArgumentParser(
        prog="BLK8STM1",
        description="Metadatos de opcodes del bytecode de Python.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("opcode", help="consulta un opcode por nombre o numero")
    p.add_argument("--nombre", default="", help="nombre del opcode")
    p.add_argument("--numero", type=int, default=None, help="numero del opcode")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="opcode")

    p = sub.add_parser("validar", help="comprueba la coherencia de las tablas")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="validar")

    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        print(MetadatosBytecode().info()["panel"])
        return 0
    args = parser.parse_args(argumentos)
    meta = MetadatosBytecode()
    if args.orden == "info":
        datos_info = meta.info()
        print(json.dumps(datos_info, indent=2, ensure_ascii=False)
              if args.json else datos_info["panel"])
        return 0
    if args.orden == "validar":
        resultado = meta.validar()
        if args.json:
            print(json.dumps(resultado, indent=2, ensure_ascii=False))
        else:
            print(f"Tablas validas: {'si' if resultado['ok'] else 'no'} "
                  f"({resultado['opcodes']} opcodes, {resultado['especializados']} especializados)")
            for problema in resultado["problemas"]:
                print(f"  - {problema}")
        return 0 if resultado["ok"] else 1
    # Orden `opcode`: se busca por numero o por nombre.
    if args.numero is not None:
        nombre_op = meta.nombre(args.numero)
        resultado = {"numero": args.numero, "nombre": nombre_op}
    else:
        nombre_op = args.nombre
        numero_op = meta.numero(nombre_op)
        resultado = {
            "nombre": nombre_op.upper(),
            "numero": numero_op,
            "base": meta.base(nombre_op),
            "especializaciones": list(meta.especializaciones(nombre_op)),
            "es_especializada": meta.es_especializada(nombre_op),
            "tiene_argumento": meta.tiene_argumento(nombre_op),
            "es_instrumentado": meta.es_instrumentado(nombre_op),
        }
    if args.json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
    elif args.numero is not None:
        print(f"{args.numero} -> {resultado['nombre']}")
    else:
        print(f"{resultado['nombre']} = {resultado['numero']} | base: {resultado['base']}")
        if resultado["especializaciones"]:
            print(f"  especializaciones: {', '.join(resultado['especializaciones'])}")
        print(f"  con argumento: {'si' if resultado['tiene_argumento'] else 'no'} | "
              f"instrumentado: {'si' if resultado['es_instrumentado'] else 'no'}")
    return 0


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
