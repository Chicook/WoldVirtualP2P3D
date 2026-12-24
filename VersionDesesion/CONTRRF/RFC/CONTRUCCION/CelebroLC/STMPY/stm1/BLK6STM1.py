"""
BLK6STM1 - Detector de plataforma y dispositivo (iOS y sistemas generic).

Objetivo original: copia de `get_platform_ios()` de `Lib/platform.py` de
CPython. En iOS (y solo en iOS) carga el runtime Objective-C con `ctypes`,
pide a `UIDevice` el sistema, la version y el modelo, y mira si es un
simulador. El original hacia las llamadas de `ctypes` al importar el modulo
y fallaba en otros sistemas.

Adaptacion al sistema:
  - Clase `DetectorPlataforma`: unifica la deteccion en un solo objeto.
    Carga el runtime ObjC solo cuando se usa en iOS (de forma perezosa), asi
    importar el modulo funciona en Windows, Linux, macOS y iOS.
  - `detectar()` devuelve un diccionario unificado. En iOS intenta datos
    reales por ObjC; en cualquier otro sistema (o si `ctypes`/ObjC fallan)
    usa la libreria estandar `platform` y lo marca como generico.
  - `detectar_ios()`: solo la parte ObjC, devuelve None si no es iOS.
  - `es_ios()` y `es_simulador()`: consultas rapidas sin cargar ObjC.
  - Decorador `resiliente`: si una llamada al sistema falla, se anota y se
    devuelve None en vez de romper.
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import functools  # conserva el nombre de los metodos decorados
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import logging  # registro de avisos
import platform as _platform  # datos genericos del sistema operativo
import sys  # plataforma actual y salida de pantalla
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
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

# ctypes es opcional: sin el no hay llamadas a iOS, pero el modulo funciona.
try:
    import ctypes
    from ctypes import c_char_p, c_void_p
    CTYPES_DISPONIBLE = True
except ImportError:  # pragma: no cover
    ctypes = None  # type: ignore[assignment]
    c_char_p = c_void_p = None  # type: ignore[assignment]
    CTYPES_DISPONIBLE = False

logger = logging.getLogger("BLK6STM1")


# ------------------------------------------------------------------ decorador
def resiliente(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: ejecuta `func` y, si lanza una excepcion, devuelve None.

    Las llamadas al runtime del sistema (ObjC, `ctypes`) pueden fallar en
    cualquier momento. Este decorador lo anota con `logger.debug` y devuelve
    None para que el resto del sistema siga funcionando.
    """

    @functools.wraps(func)
    def envoltura(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as err:
            logger.debug("%s fallo: %s", func.__name__, err)
            return None

    return envoltura


# ================================================================== clase principal
class DetectorPlataforma:
    """Detecta el sistema y, en iOS, el dispositivo concreto.

    Que hace:
      - `es_ios()`: True si se ejecuta en iOS (`sys.platform == "ios"`).
      - `es_simulador()`: True si el binario es de simulador iOS
        (`_multiarch` termina en "simulator").
      - `cargar_objc()`: carga el runtime Objective-C una sola vez y lo deja
        en cache (None si no esta disponible).
      - `detectar_ios()`: consulta `UIDevice` y devuelve sistema, version,
        modelo y simulador; None si no es iOS o algo falla.
      - `detectar()`: devuelve siempre un diccionario con la plataforma. Usa
        ObjC en iOS y `platform` en el resto.
      - `resumen_texto()`: texto corto para mostrar en pantalla.
      - `info()`: panel de informacion con el bloque blockchain.
    """

    def __init__(self) -> None:
        # Runtime ObjC cargado (o None). Una sola carga por objeto.
        self._objc: Any = None
        self._objc_probado = False

    # ---------------------------------------------------------- consultas rapidas
    @staticmethod
    def es_ios() -> bool:
        """Devuelve True si el interprete corre en iOS."""
        return sys.platform == "ios"

    @staticmethod
    def es_simulador() -> bool:
        """Devuelve True si es un simulador (multiarch acaba en simulator).

        Se usa `getattr` porque `_multiarch` no es un atributo oficial de
        todas las implementaciones de Python.
        """
        multiarch = getattr(sys.implementation, "_multiarch", "") or ""
        return multiarch.endswith("simulator")

    # ---------------------------------------------------------- runtime ObjC
    def cargar_objc(self) -> Any:
        """Carga el runtime Objective-C solo si hace falta.

        Si ya se intento, devuelve el resultado guardado. Si no hay ctypes,
        no es iOS o la biblioteca no se puede cargar, devuelve None.
        """
        if self._objc_probado:
            return self._objc
        self._objc_probado = True
        if not CTYPES_DISPONIBLE or not self.es_ios():
            return None
        try:
            # find_library() resuelve la biblioteca por la cache de dyld,
            # que necesita _dyld_shared_cache_contains_path() (no existe
            # antes de iOS 14). Si no la encuentra, se usa el nombre directo.
            util = ctypes.util
            ruta = util.find_library("objc") or "libobjc.dylib"
            objc = ctypes.cdll.LoadLibrary(ruta)
            objc.objc_getClass.restype = c_void_p
            objc.objc_getClass.argtypes = [c_char_p]
            objc.sel_registerName.restype = c_void_p
            objc.sel_registerName.argtypes = [c_char_p]
            self._objc = objc
        except Exception as err:
            logger.debug("Runtime ObjC no disponible: %s", err)
            self._objc = None
        return self._objc

    @resiliente
    def detectar_ios(self) -> dict[str, Any] | None:
        """Lee el dispositivo con Objective-C y devuelve sus datos.

        Hace lo mismo que el `get_platform_ios()` original:
        [UIDevice currentDevice] -> systemName, systemVersion, model y
        los convierte con UTF8String. Devuelve None si no es iOS o si el
        runtime ObjC no esta disponible.
        """
        objc = self.cargar_objc()
        if objc is None:
            return None
        # Casi todos los metodos devuelven objetos ObjC; los usados no
        # llevan argumentos (ademas del selector).
        objc.objc_msgSend.restype = c_void_p
        objc.objc_msgSend.argtypes = [c_void_p, c_void_p]

        # Equivale a: device = [UIDevice currentDevice]
        uid_device = objc.objc_getClass(b"UIDevice")
        sel_current = objc.sel_registerName(b"currentDevice")
        device = objc.objc_msgSend(uid_device, sel_current)

        # Equivale a: [device systemVersion], [device systemName], [device model]
        sel_version = objc.sel_registerName(b"systemVersion")
        sel_name = objc.sel_registerName(b"systemName")
        sel_model = objc.sel_registerName(b"model")
        obj_version = objc.objc_msgSend(device, sel_version)
        obj_name = objc.objc_msgSend(device, sel_name)
        obj_model = objc.objc_msgSend(device, sel_model)

        # UTF8String devuelve un const char*; se cambia el tipo de retorno.
        sel_utf8 = objc.sel_registerName(b"UTF8String")
        objc.objc_msgSend.restype = c_char_p
        sistema = objc.objc_msgSend(obj_name, sel_utf8).decode()
        version = objc.objc_msgSend(obj_version, sel_utf8).decode()
        modelo = objc.objc_msgSend(obj_model, sel_utf8).decode()
        return {
            "sistema": sistema,
            "version": version,
            "modelo": modelo,
            "simulador": self.es_simulador(),
            "fuente": "objc",
        }

    # ---------------------------------------------------------- deteccion unificada
    def detectar(self) -> dict[str, Any]:
        """Devuelve los datos de la plataforma actual como diccionario.

        Claves:
            plataforma : sys.platform (ios, win32, linux, darwin...)
            sistema    : nombre legible (iOS, Windows, Linux, Darwin)
            version    : version del sistema
            modelo     : modelo del dispositivo (iOS) o arquitectura (resto)
            simulador  : True/False
            origen     : "objc" (datos reales iOS) o "generico" (stdlib)
        """
        ios = self.detectar_ios() if self.es_ios() else None
        if ios is not None:
            return {
                "plataforma": sys.platform,
                "sistema": ios["sistema"],
                "version": ios["version"],
                "modelo": ios["modelo"],
                "simulador": ios["simulador"],
                "origen": ios["fuente"],
            }
        # Resto de sistemas o iOS sin ObjC: datos genericos de la libreria
        # estandar, sin cargar ninguna biblioteca del sistema.
        try:
            sistema = _platform.system() or sys.platform
            version = _platform.release() or "desconocida"
            modelo = _platform.machine() or "desconocido"
        except Exception as err:  # pragma: no cover
            logger.debug("platform fallo: %s", err)
            sistema, version, modelo = sys.platform, "desconocida", "desconocido"
        return {
            "plataforma": sys.platform,
            "sistema": sistema,
            "version": version,
            "modelo": modelo,
            "simulador": self.es_simulador(),
            "origen": "generico",
        }

    def resumen_texto(self) -> str:
        """Devuelve una linea corta con los datos de la plataforma."""
        datos = self.detectar()
        return (
            f"{datos['sistema']} {datos['version']} | modelo: {datos['modelo']} | "
            f"simulador: {'si' if datos['simulador'] else 'no'} | origen: {datos['origen']}"
        )

    # ---------------------------------------------------------- informacion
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


# ------------------------------------------------------------------ compatibilidad
# [NUEVO - COMENTADO POR EL MOMENTO]
# El original exponia `get_platform_ios()` como funcion de modulo. Si otro
# codigo la llama, se puede recuperar con este atajo:
#
# def get_platform_ios() -> tuple[str, str, str, bool] | None:
#     """Atajo antiguo: devuelve (sistema, version, modelo, simulador)."""
#     datos = DetectorPlataforma().detectar_ios()
#     if datos is None:
#         return None
#     return datos["sistema"], datos["version"], datos["modelo"], datos["simulador"]
#
# [NUEVO - COMENTADO POR EL MOMENTO]
# Subrutina sugerida para detectar Android con las propiedades del sistema,
# si mas adelante se necesita. Lee `ro.build.version.release` del entorno.
#
# def detectar_android(self) -> dict[str, Any] | None:
#     """Devuelve datos de Android leyendo propiedades, o None."""
#     import os
#     if "ANDROID_ROOT" not in os.environ:
#         return None
#     return {"sistema": "Android", "version": os.environ.get("ANDROID_VERSION", "")}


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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK6STM1"}, HASH_GENESIS)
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
    "BLK6STM1 - DETECTOR DE PLATAFORMA Y DISPOSITIVO",
    "",
    "QUE HACE:",
    "  Detecta el sistema operativo y, en iOS, el dispositivo concreto",
    "  (sistema, version, modelo y si es simulador) usando el runtime",
    "  Objective-C con ctypes. En otros sistemas da datos genericos con",
    "  la libreria estandar platform. Nunca falla si falta algo.",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK6STM1.py detectar",
    "              python stm1/BLK6STM1.py detectar --json",
    "              python stm1/BLK6STM1.py info",
    "  en codigo:  from stm1.BLK6STM1 import DetectorPlataforma",
    "              d = DetectorPlataforma()",
    "              d.detectar()        -> diccionario de la plataforma",
    "              d.detectar_ios()    -> datos ObjC o None",
    "              d.es_ios() / d.es_simulador()",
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
            "modulo": "BLK6STM1",
            "descripcion": "Detector de plataforma: datos ObjC en iOS y datos genericos en el resto, con clase DetectorPlataforma.",
            "uso": "DetectorPlataforma().detectar() | python stm1/BLK6STM1.py detectar|info",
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
    """Crea el parser con las ordenes: detectar e info."""
    parser = argparse.ArgumentParser(
        prog="BLK6STM1",
        description="Detector de plataforma y dispositivo.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("detectar", help="muestra los datos de la plataforma actual")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="detectar")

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
        print(DetectorPlataforma().info()["panel"])
        return 0
    args = parser.parse_args(argumentos)
    if args.orden == "info":
        datos = DetectorPlataforma().info()
        if args.json:
            print(json.dumps(datos, indent=2, ensure_ascii=False))
        else:
            print(datos["panel"])
        return 0
    detector = DetectorPlataforma()
    datos = detector.detectar()
    if args.json:
        print(json.dumps(datos, indent=2, ensure_ascii=False))
    else:
        print(detector.resumen_texto())
    return 0


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())