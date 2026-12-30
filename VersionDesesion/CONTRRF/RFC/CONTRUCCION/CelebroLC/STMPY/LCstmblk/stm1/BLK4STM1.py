"""
BLK4STM1 - Modulo de compatibilidad de nombres Python 2 <-> Python 3.

Origen: este codigo es una copia de `Lib/_compat_pickle.py` de CPython
(antes `lib2to3.fixes.fix_imports.MAPPING`). Sirve para que `pickle` pueda
leer datos creados con Python 2 en Python 3, y viceversa.

Que hace:
  - `IMPORT_MAPPING`: traduce nombres de modulos antiguos (p. ej.
    `__builtin__` -> `builtins`, `Queue` -> `queue`).
  - `NAME_MAPPING`: traduce pares (modulo, nombre) que cambiaron de nombre
    (p. ej. `('__builtin__', 'xrange')` -> `('builtins', 'range')`).
  - `REVERSE_IMPORT_MAPPING` y `REVERSE_NAME_MAPPING`: las tablas al reves,
    para convertir nombres nuevos a antiguos (pickle con protocolo < 3).
  - `pickle.find_class` usa esta regla: primero busca el par (modulo, nombre)
    en `NAME_MAPPING` y, si no esta, traduce solo el modulo con
    `IMPORT_MAPPING`.

Refactor:
  - Clase `TablaCompatibilidad`: unifica las cuatro tablas en un objeto.
    Traduce en ambos sentidos con busquedas O(1) y calcula las tablas
    inversas solo cuando se piden (de forma perezosa) y las guarda en cache.
  - Clase `CLI`: ordenes de linea de comandos para consultar y comprobar
    las traducciones, con salida en texto o JSON.
  - Las tablas de nivel de modulo se mantienen con los mismos nombres para
    no romper a `pickle` ni a codigo que ya las importe.
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
from typing import Any  # tipo generico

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


# ================================================================== tablas
# Comentario original: este modulo mapea nombres de Python 2 a Python 3
# para pickle. Es una copia de lib2to3.fixes.fix_imports.MAPPING porque
# lib2to3 usa pickle y podria causar una importacion recursiva.

IMPORT_MAPPING: dict[str, str] = {
    '__builtin__': 'builtins',
    'copy_reg': 'copyreg',
    'Queue': 'queue',
    'SocketServer': 'socketserver',
    'ConfigParser': 'configparser',
    'repr': 'reprlib',
    'tkFileDialog': 'tkinter.filedialog',
    'tkSimpleDialog': 'tkinter.simpledialog',
    'tkColorChooser': 'tkinter.colorchooser',
    'tkCommonDialog': 'tkinter.commondialog',
    'Dialog': 'tkinter.dialog',
    'Tkdnd': 'tkinter.dnd',
    'tkFont': 'tkinter.font',
    'tkMessageBox': 'tkinter.messagebox',
    'ScrolledText': 'tkinter.scrolledtext',
    'Tkconstants': 'tkinter.constants',
    'ttk': 'tkinter.ttk',
    'Tkinter': 'tkinter',
    'markupbase': '_markupbase',
    '_winreg': 'winreg',
    'thread': '_thread',
    'dummy_thread': '_dummy_thread',
    'dbhash': 'dbm.bsd',
    'dumbdbm': 'dbm.dumb',
    'dbm': 'dbm.ndbm',
    'gdbm': 'dbm.gnu',
    'xmlrpclib': 'xmlrpc.client',
    'SimpleXMLRPCServer': 'xmlrpc.server',
    'httplib': 'http.client',
    'htmlentitydefs': 'html.entities',
    'HTMLParser': 'html.parser',
    'Cookie': 'http.cookies',
    'cookielib': 'http.cookiejar',
    'BaseHTTPServer': 'http.server',
    'test.test_support': 'test.support',
    'commands': 'subprocess',
    'urlparse': 'urllib.parse',
    'robotparser': 'urllib.robotparser',
    'urllib2': 'urllib.request',
    'anydbm': 'dbm',
    '_abcoll': 'collections.abc',
}

# Reglas de renombrado simples. Se ignoran las reglas mas complejas
# (p. ej. nombres dentro de urllib y types). Se aplican antes de las de
# importacion.
NAME_MAPPING: dict[tuple[str, str], tuple[str, str]] = {
    ('__builtin__', 'xrange'):     ('builtins', 'range'),
    ('__builtin__', 'reduce'):     ('functools', 'reduce'),
    ('__builtin__', 'intern'):     ('sys', 'intern'),
    ('__builtin__', 'unichr'):     ('builtins', 'chr'),
    ('__builtin__', 'unicode'):    ('builtins', 'str'),
    ('__builtin__', 'long'):       ('builtins', 'int'),
    ('itertools', 'izip'):         ('builtins', 'zip'),
    ('itertools', 'imap'):         ('builtins', 'map'),
    ('itertools', 'ifilter'):      ('builtins', 'filter'),
    ('itertools', 'ifilterfalse'): ('itertools', 'filterfalse'),
    ('itertools', 'izip_longest'): ('itertools', 'zip_longest'),
    ('UserDict', 'IterableUserDict'): ('collections', 'UserDict'),
    ('UserList', 'UserList'): ('collections', 'UserList'),
    ('UserString', 'UserString'): ('collections', 'UserString'),
    ('whichdb', 'whichdb'): ('dbm', 'whichdb'),
    ('_socket', 'fromfd'): ('socket', 'fromfd'),
    ('_multiprocessing', 'Connection'): ('multiprocessing.connection', 'Connection'),
    ('multiprocessing.process', 'Process'): ('multiprocessing.context', 'Process'),
    ('multiprocessing.forking', 'Popen'): ('multiprocessing.popen_fork', 'Popen'),
    ('urllib', 'ContentTooShortError'): ('urllib.error', 'ContentTooShortError'),
    ('urllib', 'getproxies'): ('urllib.request', 'getproxies'),
    ('urllib', 'pathname2url'): ('urllib.request', 'pathname2url'),
    ('urllib', 'quote_plus'): ('urllib.parse', 'quote_plus'),
    ('urllib', 'quote'): ('urllib.parse', 'quote'),
    ('urllib', 'unquote_plus'): ('urllib.parse', 'unquote_plus'),
    ('urllib', 'unquote'): ('urllib.parse', 'unquote'),
    ('urllib', 'url2pathname'): ('urllib.request', 'url2pathname'),
    ('urllib', 'urlcleanup'): ('urllib.request', 'urlcleanup'),
    ('urllib', 'urlencode'): ('urllib.parse', 'urlencode'),
    ('urllib', 'urlopen'): ('urllib.request', 'urlopen'),
    ('urllib', 'urlretrieve'): ('urllib.request', 'urlretrieve'),
    ('urllib2', 'HTTPError'): ('urllib.error', 'HTTPError'),
    ('urllib2', 'URLError'): ('urllib.error', 'URLError'),
}

# Excepciones de Python 2. Se añaden a NAME_MAPPING como
# ('exceptions', nombre) -> ('builtins', nombre).
PYTHON2_EXCEPTIONS = (
    "ArithmeticError",
    "AssertionError",
    "AttributeError",
    "BaseException",
    "BufferError",
    "BytesWarning",
    "DeprecationWarning",
    "EOFError",
    "EnvironmentError",
    "Exception",
    "FloatingPointError",
    "FutureWarning",
    "GeneratorExit",
    "IOError",
    "ImportError",
    "ImportWarning",
    "IndentationError",
    "IndexError",
    "KeyError",
    "KeyboardInterrupt",
    "LookupError",
    "MemoryError",
    "NameError",
    "NotImplementedError",
    "OSError",
    "OverflowError",
    "PendingDeprecationWarning",
    "ReferenceError",
    "RuntimeError",
    "RuntimeWarning",
    # StandardError desaparece en Python 3, se mapea a Exception.
    "StopIteration",
    "SyntaxError",
    "SyntaxWarning",
    "SystemError",
    "SystemExit",
    "TabError",
    "TypeError",
    "UnboundLocalError",
    "UnicodeDecodeError",
    "UnicodeEncodeError",
    "UnicodeError",
    "UnicodeTranslateError",
    "UnicodeWarning",
    "UserWarning",
    "ValueError",
    "Warning",
    "ZeroDivisionError",
)

try:
    WindowsError  # solo existe en Windows; se añade si esta disponible
except NameError:
    pass
else:
    PYTHON2_EXCEPTIONS += ("WindowsError",)

# Rellena NAME_MAPPING con las excepciones de Python 2.
for excname in PYTHON2_EXCEPTIONS:
    NAME_MAPPING[("exceptions", excname)] = ("builtins", excname)

# Excepciones de multiprocessing que cambiaron de modulo en Python 3.
MULTIPROCESSING_EXCEPTIONS = (
    'AuthenticationError',
    'BufferTooShort',
    'ProcessError',
    'TimeoutError',
)

for excname in MULTIPROCESSING_EXCEPTIONS:
    NAME_MAPPING[("multiprocessing", excname)] = ("multiprocessing.context", excname)


def _invertir(mapa: dict[Any, Any]) -> dict[Any, Any]:
    """Funcion concreta: devuelve el diccionario inverso de `mapa`.

    Lanza `ValueError` si dos claves apuntan al mismo valor, porque el
    inverso perderia una de ellas (el original lo comprobaba con `assert`).
    """
    inverso = {valor: clave for clave, valor in mapa.items()}
    if len(inverso) != len(mapa):
        raise ValueError("La tabla de compatibilidad tiene valores repetidos.")
    return inverso


# Tablas inversas (Python 3 -> Python 2). Se dejan a nivel de modulo con
# los mismos nombres que el modulo original por compatibilidad. La clase
# `TablaCompatibilidad` puede construir las suyas de forma perezosa.
# Copia de las tablas base (antes de las reglas no mutuas) para que la
# clase TablaCompatibilidad pueda invertirlas sin choques.
_BASE_IMPORT = dict(IMPORT_MAPPING)
_BASE_NAME = dict(NAME_MAPPING)

REVERSE_IMPORT_MAPPING: dict[str, str] = _invertir(IMPORT_MAPPING)
REVERSE_NAME_MAPPING: dict[tuple[str, str], tuple[str, str]] = _invertir(NAME_MAPPING)
# Copia de las tablas inversas base para saber luego que reglas son extras.
_REVERSO_IMPORT_BASE = dict(REVERSE_IMPORT_MAPPING)
_REVERSO_NOMBRE_BASE = dict(REVERSE_NAME_MAPPING)

# Reglas que no son mutuas (solo existen en un sentido).
IMPORT_MAPPING.update({
    'cPickle': 'pickle',
    '_elementtree': 'xml.etree.ElementTree',
    'FileDialog': 'tkinter.filedialog',
    'SimpleDialog': 'tkinter.simpledialog',
    'DocXMLRPCServer': 'xmlrpc.server',
    'SimpleHTTPServer': 'http.server',
    # Compatibilidad con pickles antiguos guardados con versiones viejas de Python 3.
    'UserDict': 'collections',
    'UserList': 'collections',
    'UserString': 'collections',
    'whichdb': 'dbm',
    'StringIO': 'io',
    'cStringIO': 'io',
})

REVERSE_IMPORT_MAPPING.update({
    '_bz2': 'bz2',
    '_dbm': 'dbm',
    '_functools': 'functools',
    '_gdbm': 'gdbm',
    '_pickle': 'pickle',
})

NAME_MAPPING.update({
    ('__builtin__', 'basestring'): ('builtins', 'str'),
    ('exceptions', 'StandardError'): ('builtins', 'Exception'),
    ('UserDict', 'UserDict'): ('collections', 'UserDict'),
    ('socket', '_socketobject'): ('socket', 'SocketType'),
})

REVERSE_NAME_MAPPING.update({
    ('_functools', 'reduce'): ('__builtin__', 'reduce'),
    ('tkinter.filedialog', 'FileDialog'): ('FileDialog', 'FileDialog'),
    ('tkinter.filedialog', 'LoadFileDialog'): ('FileDialog', 'LoadFileDialog'),
    ('tkinter.filedialog', 'SaveFileDialog'): ('FileDialog', 'SaveFileDialog'),
    ('tkinter.simpledialog', 'SimpleDialog'): ('SimpleDialog', 'SimpleDialog'),
    ('xmlrpc.server', 'ServerHTMLDoc'): ('DocXMLRPCServer', 'ServerHTMLDoc'),
    ('xmlrpc.server', 'XMLRPCDocGenerator'):
        ('DocXMLRPCServer', 'XMLRPCDocGenerator'),
    ('xmlrpc.server', 'DocXMLRPCRequestHandler'):
        ('DocXMLRPCServer', 'DocXMLRPCRequestHandler'),
    ('xmlrpc.server', 'DocXMLRPCServer'):
        ('DocXMLRPCServer', 'DocXMLRPCServer'),
    ('xmlrpc.server', 'DocCGIXMLRPCRequestHandler'):
        ('DocXMLRPCServer', 'DocCGIXMLRPCRequestHandler'),
    ('http.server', 'SimpleHTTPRequestHandler'):
        ('SimpleHTTPServer', 'SimpleHTTPRequestHandler'),
    ('_socket', 'socket'): ('socket', '_socketobject'),
})

# Excepciones de OSError que solo existen en Python 3.
PYTHON3_OSERROR_EXCEPTIONS = (
    'BrokenPipeError',
    'ChildProcessError',
    'ConnectionAbortedError',
    'ConnectionError',
    'ConnectionRefusedError',
    'ConnectionResetError',
    'FileExistsError',
    'FileNotFoundError',
    'InterruptedError',
    'IsADirectoryError',
    'NotADirectoryError',
    'PermissionError',
    'ProcessLookupError',
    'TimeoutError',
)

for excname in PYTHON3_OSERROR_EXCEPTIONS:
    REVERSE_NAME_MAPPING[('builtins', excname)] = ('exceptions', 'OSError')

# Excepciones de ImportError que solo existen en Python 3.
PYTHON3_IMPORTERROR_EXCEPTIONS = (
    'ImportCycleError',
    'ModuleNotFoundError',
)

for excname in PYTHON3_IMPORTERROR_EXCEPTIONS:
    REVERSE_NAME_MAPPING[('builtins', excname)] = ('exceptions', 'ImportError')
del excname

# Reglas inversas que no salen de invertir la tabla base (se añadieron a mano).
_REVERSO_IMPORT_EXTRA = {
    clave: valor for clave, valor in REVERSE_IMPORT_MAPPING.items()
    if clave not in _REVERSO_IMPORT_BASE
}
_REVERSO_NOMBRE_EXTRA = {
    clave: valor for clave, valor in REVERSE_NAME_MAPPING.items()
    if clave not in _REVERSO_NOMBRE_BASE
}


# ================================================================== clase 1: tabla
class TablaCompatibilidad:
    """Unifica las tablas de compatibilidad en un solo objeto.

    Que aporta frente a usar los diccionarios sueltos:
      - Una sola forma de traducir en los dos sentidos: `mapear_nombre` y
        `revertir_nombre` aplican la misma regla que `pickle.find_class`
        (primero el par modulo+nombre, si no solo el modulo).
      - Traduccion directa de un modulo con `mapear_importacion` y
        `revertir_importacion`.
      - Las tablas inversas se calculan solo cuando hacen falta (perezoso) y
        se guardan en cache; si no se revierte nunca, no se gastan en crearlas.
      - `actualizar()` añade reglas nuevas y borra la cache de inversos para
        que no queden datos viejos.
      - Copia las tablas al construirse, asi no modifica las de modulo.
    """

    def __init__(
        self,
        import_mapping: dict[str, str] | None = None,
        name_mapping: dict[tuple[str, str], tuple[str, str]] | None = None,
        reverso_import_extra: dict[str, str] | None = None,
        reverso_nombre_extra: dict[tuple[str, str], tuple[str, str]] | None = None,
    ) -> None:
        # Si no se pasan tablas, usa las de nivel de modulo (copia).
        if import_mapping is None:
            # Tablas finales para traducir de Python 2 a Python 3.
            self.import_mapping: dict[str, str] = dict(IMPORT_MAPPING)
            self.name_mapping: dict[tuple[str, str], tuple[str, str]] = dict(NAME_MAPPING)
            # Tablas base (invertibles) y extras para traducir al reves.
            self._base_import: dict[str, str] = dict(_BASE_IMPORT)
            self._base_name: dict[tuple[str, str], tuple[str, str]] = dict(_BASE_NAME)
            self._reverso_import_extra: dict[str, str] = dict(_REVERSO_IMPORT_EXTRA)
            self._reverso_nombre_extra: dict[tuple[str, str], tuple[str, str]] = dict(_REVERSO_NOMBRE_EXTRA)
        else:
            # Tablas propias: la inversa sale de invertir estas mismas.
            self.import_mapping = dict(import_mapping)
            self.name_mapping = dict({} if name_mapping is None else name_mapping)
            self._base_import = dict(import_mapping)
            self._base_name = dict({} if name_mapping is None else name_mapping)
            self._reverso_import_extra = dict(reverso_import_extra or {})
            self._reverso_nombre_extra = dict(reverso_nombre_extra or {})
        # Cache de tablas inversas: None = aun no calculadas.
        self._reverso_import: dict[str, str] | None = None
        self._reverso_nombre: dict[tuple[str, str], tuple[str, str]] | None = None

    # ---------------------------------------------------------- internas
    def _reversos(self) -> tuple[dict[str, str], dict[tuple[str, str], tuple[str, str]]]:
        """Calcula las tablas inversas una sola vez y las guarda en cache.

        Invierte las tablas base (que no tienen valores repetidos) y luego
        añade las reglas inversas extra. Asi no se pierde ninguna regla
        cuando dos modulos distintos apuntan al mismo modulo nuevo.
        """
        if self._reverso_import is None or self._reverso_nombre is None:
            self._reverso_import = _invertir(self._base_import)
            self._reverso_import.update(self._reverso_import_extra)
            self._reverso_nombre = _invertir(self._base_name)
            self._reverso_nombre.update(self._reverso_nombre_extra)
        return self._reverso_import, self._reverso_nombre

    def _invalidar_cache(self) -> None:
        """Borra las tablas inversas para recalcularlas en el proximo uso."""
        self._reverso_import = None
        self._reverso_nombre = None

    # ---------------------------------------------------------- traduccion
    def mapear_importacion(self, modulo: str) -> str:
        """Traduce un modulo de Python 2 a Python 3. Si no hay regla, lo
        devuelve igual. Busqueda O(1) en el diccionario."""
        return self.import_mapping.get(modulo, modulo)

    def mapear_nombre(self, modulo: str, nombre: str) -> tuple[str, str]:
        """Traduce un par (modulo, nombre) de Python 2 a Python 3.

        Aplica la misma regla que `pickle.find_class`: primero busca el par
        exacto en `name_mapping`; si no existe, traduce solo el modulo.
        """
        par = (modulo, nombre)
        if par in self.name_mapping:
            return self.name_mapping[par]
        return self.mapear_importacion(modulo), nombre

    def revertir_importacion(self, modulo: str) -> str:
        """Traduce un modulo de Python 3 a Python 2 (usa la tabla inversa)."""
        reverso, _ = self._reversos()
        return reverso.get(modulo, modulo)

    def revertir_nombre(self, modulo: str, nombre: str) -> tuple[str, str]:
        """Traduce un par (modulo, nombre) de Python 3 a Python 2."""
        _, reverso_nombre = self._reversos()
        par = (modulo, nombre)
        if par in reverso_nombre:
            return reverso_nombre[par]
        return self.revertir_importacion(modulo), nombre

    # ---------------------------------------------------------- mantenimiento
    def actualizar(
        self,
        import_mapping: dict[str, str] | None = None,
        name_mapping: dict[tuple[str, str], tuple[str, str]] | None = None,
    ) -> None:
        """Añade reglas nuevas a las tablas y borra la cache de inversos.

        Cada regla nueva se añade tambien a la tabla inversa (extra) para
        que `revertir_*` la encuentre en el proximo calculo.
        """
        if import_mapping:
            self.import_mapping.update(import_mapping)
            self._reverso_import_extra.update({v: k for k, v in import_mapping.items()})
        if name_mapping:
            self.name_mapping.update(name_mapping)
            self._reverso_nombre_extra.update({v: k for k, v in name_mapping.items()})
        self._invalidar_cache()

    def estadisticas(self) -> dict[str, int]:
        """Devuelve el numero de reglas de cada tabla."""
        return {
            "import_mapping": len(self.import_mapping),
            "name_mapping": len(self.name_mapping),
            "reverse_import_mapping": len(self._reversos()[0]),
            "reverse_name_mapping": len(self._reversos()[1]),
        }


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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK4STM1"}, HASH_GENESIS)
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
    "BLK4STM1 - COMPATIBILIDAD DE NOMBRES PYTHON 2 <-> PYTHON 3",
    "",
    "QUE HACE:",
    "  Copia de _compat_pickle de CPython. Traduce nombres de modulos y",
    "  simbolos de Python 2 a Python 3 (y al reves) para que pickle lea y",
    "  escriba datos antiguos. Tablas: IMPORT_MAPPING, NAME_MAPPING y sus",
    "  inversas. Clase TablaCompatibilidad unifica las busquedas con cache",
    "  perezosa de las tablas inversas. Clase CLI da las ordenes.",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK4STM1.py mapear --modulo __builtin__ --nombre xrange",
    "              python stm1/BLK4STM1.py revertir --modulo builtins --nombre range",
    "              python stm1/BLK4STM1.py resumen",
    "              python stm1/BLK4STM1.py info",
    "  en codigo:  from stm1.BLK4STM1 import TablaCompatibilidad",
    "              t = TablaCompatibilidad()",
    "              t.mapear_nombre('__builtin__', 'xrange')  -> ('builtins', 'range')",
    "  compat:     IMPORT_MAPPING, NAME_MAPPING, REVERSE_IMPORT_MAPPING,",
    "              REVERSE_NAME_MAPPING se mantienen para pickle.",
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
            "modulo": "BLK4STM1",
            "descripcion": "Tabla de compatibilidad Python 2 <-> Python 3 para pickle, con clase TablaCompatibilidad y CLI.",
            "uso": "python stm1/BLK4STM1.py mapear|revertir|resumen|info",
        }
    )
    return cadena


# ================================================================== clase 2: CLI
class CLI:
    """Ordenes de linea de comandos para consultar la tabla de compatibilidad.

    Cada orden es un metodo `cmd_*`. La salida sale en texto o en JSON
    segun `args.json`. La tabla se crea una vez en el constructor.
    """

    def __init__(self) -> None:
        # Una sola tabla por ejecucion; las ordenes la comparten.
        self.tabla = TablaCompatibilidad()

    # ---------------------------------------------------------- salida
    def imprimir(self, datos: object, como_json: bool) -> None:
        """Muestra `datos` en pantalla como JSON o como texto."""
        if como_json:
            print(json.dumps(datos, indent=2, ensure_ascii=False))
        else:
            print(datos)

    # ---------------------------------------------------------- ordenes
    def cmd_mapear(self, args: argparse.Namespace) -> int:
        """Orden `mapear`: traduce un nombre de Python 2 a Python 3.

        Si se da `--nombre`, traduce el par (modulo, nombre) con la regla de
        pickle; si no, traduce solo el modulo. Muestra si hubo cambio.
        Devuelve 0 siempre.
        """
        if args.nombre:
            modulo, nombre = self.tabla.mapear_nombre(args.modulo, args.nombre)
            entrada = f"{args.modulo}.{args.nombre}"
            salida = f"{modulo}.{nombre}"
        else:
            modulo, nombre = self.tabla.mapear_importacion(args.modulo), None
            entrada = args.modulo
            salida = modulo
        resultado = {
            "sentido": "py2->py3",
            "entrada": entrada,
            "salida": salida,
            "cambio": entrada != salida,
            "modulo": modulo,
            "nombre": nombre,
        }
        if args.json:
            self.imprimir(resultado, True)
        else:
            print(f"{entrada}  ->  {salida}  ({'cambia' if resultado['cambio'] else 'sin regla, igual'})")
        return 0

    def cmd_revertir(self, args: argparse.Namespace) -> int:
        """Orden `revertir`: traduce un nombre de Python 3 a Python 2.

        Igual que `mapear` pero al reves, usando las tablas inversas.
        Devuelve 0 siempre.
        """
        if args.nombre:
            modulo, nombre = self.tabla.revertir_nombre(args.modulo, args.nombre)
            entrada = f"{args.modulo}.{args.nombre}"
            salida = f"{modulo}.{nombre}"
        else:
            modulo, nombre = self.tabla.revertir_importacion(args.modulo), None
            entrada = args.modulo
            salida = modulo
        resultado = {
            "sentido": "py3->py2",
            "entrada": entrada,
            "salida": salida,
            "cambio": entrada != salida,
            "modulo": modulo,
            "nombre": nombre,
        }
        if args.json:
            self.imprimir(resultado, True)
        else:
            print(f"{entrada}  ->  {salida}  ({'cambia' if resultado['cambio'] else 'sin regla, igual'})")
        return 0

    def cmd_resumen(self, args: argparse.Namespace) -> int:
        """Orden `resumen`: muestra cuantas reglas tiene cada tabla."""
        datos = self.tabla.estadisticas()
        if args.json:
            self.imprimir(datos, True)
        else:
            for clave, valor in datos.items():
                print(f"{clave:<24}: {valor}")
        return 0

    def cmd_info(self, args: argparse.Namespace) -> int:
        """Orden `info`: muestra el panel de informacion del modulo.

        Crea la cadena de bloques local, toma el hash SHA-256 del bloque de
        informacion y dibuja el panel con la descripcion, el uso y el hash.
        Con `--json` devuelve el panel y la cadena completa. Devuelve 0.
        """
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        panel = crear_panel(lineas)
        if args.json:
            self.imprimir(
                {
                    "panel": panel,
                    "cadena": [b.como_diccionario() for b in cadena.bloques],
                    "valida": cadena.es_valida(),
                },
                True,
            )
        else:
            print(panel)
        return 0


# ------------------------------------------------------------------ parser y arranque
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
    """Crea el parser con las ordenes: mapear, revertir, resumen e info."""
    cli = CLI()
    parser = argparse.ArgumentParser(
        prog="BLK4STM1",
        description="Compatibilidad de nombres Python 2 <-> Python 3 (pickle).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("mapear", help="traduce un nombre de Python 2 a Python 3")
    p.add_argument("--modulo", required=True, help="modulo a traducir")
    p.add_argument("--nombre", default="", help="nombre dentro del modulo (opcional)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_mapear)

    p = sub.add_parser("revertir", help="traduce un nombre de Python 3 a Python 2")
    p.add_argument("--modulo", required=True, help="modulo a traducir")
    p.add_argument("--nombre", default="", help="nombre dentro del modulo (opcional)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_revertir)

    p = sub.add_parser("resumen", help="cuenta las reglas de cada tabla")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_resumen)

    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_info)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        CLI().cmd_info(argparse.Namespace(json=False))
        return 0
    args = parser.parse_args(argumentos)
    return int(args.func(args))


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
