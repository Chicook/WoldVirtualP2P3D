"""
BLK10STM1 - Metaclass de clases abstractas (ABCMeta) y constructor BKPRCN.

Objetivo original: copia de `ABCMeta` de `Lib/abc.py` de CPython. Es la
metaclass que crea las clases base abstractas (ABC): calcula que metodos son
abstractos, permite registrar subclases virtuales (`register`), mantiene
caches de `isinstance`/`issubclass` y obliga a las subclases a implementar
los metodos abstractos.

Adaptacion al sistema:
  - `ABCMeta` completado: faltaban `WeakSet` (de `weakref`) y
    `get_cache_token()` (aqui devuelve el contador de invalidacion).
    Los dos sitios que anotan el resultado en las caches (positiva o
    negativa) se unifican en un solo metodo `_anotar_en_cache`.
  - Clase `ConsTructorBKPRCN`: importa los 9 modulos anteriores (BLK1STM1 a
    BLK9STM1), instancia la clase principal de cada uno y crea una carpeta
    `CNT_<UUID>` con un uuid unico para esa construccion. Dentro escribe
    `manifiesto.json` (modulos e instancias) y `bloque.json` (bloque de
    informacion con su hash SHA-256).
  - Decorador `resiliente`: si un modulo no se puede importar, lo anota y
    devuelve None en vez de romper la construccion.
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones. La
carpeta solo se crea al instanciar `ConsTructorBKPRCN`.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import functools  # conserva el nombre de los metodos decorados
import hashlib  # calcula el SHA-256 del bloque de informacion
import importlib  # importa los bloques BLK1..BLK9 por nombre
import json  # imprime y ordena los datos
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
import uuid  # genera el identificador unico de la construccion
from datetime import datetime, timezone  # marca de tiempo del bloque
from pathlib import Path  # carpeta de la construccion
from typing import Any, Callable  # tipos genericos
from weakref import WeakSet  # caches debiles de ABCMeta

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


# ------------------------------------------------------------------ decorador
def resiliente(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: si `func` lanza una excepcion, devuelve None.

    Se usa al importar bloques: si un modulo falta o falla, la construccion
    sigue con los demas en vez de romperse.
    """

    @functools.wraps(func)
    def envoltura(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception:
            return None

    return envoltura


# ------------------------------------------------------------------ ABCMeta
def get_cache_token() -> int:
    """Devuelve el contador de invalidacion de las caches de ABCMeta.

    Sube cada vez que se registra una subclase virtual. Sirve para saber si
    una cache externa de `isinstance` quedo vieja.
    """
    return ABCMeta._abc_invalidation_counter


class ABCMeta(type):
    """Metaclass para definir clases base abstractas (ABC).

    Un ABC se puede heredar directamente y actua como mixin. Tambien se
    pueden registrar clases no relacionadas (incluso de la biblioteca
    estandar) como "subclases virtuales" con `register`: `issubclass()` las
    da por validas, pero no aparecen en el MRO ni se heredan sus metodos.
    """

    # Contador global: sube al registrar una subclase virtual y obliga a
    # limpiar la cache negativa en el siguiente uso.
    _abc_invalidation_counter = 0

    # Anotaciones de los atributos que se crean en `__new__`.
    __abstractmethods__: Any
    _abc_registry: Any
    _abc_cache: Any
    _abc_negative_cache: Any
    _abc_negative_cache_version: Any

    def __new__(mcls, name, bases, namespace, /, **kwargs):
        """Crea la clase y calcula sus metodos abstractos.

        Un metodo es abstracto si el propio namespace lo marca con
        `__isabstractmethod__` o si lo hereda de una base sin implementarlo.
        Guarda el conjunto en `__abstractmethods__` y crea las caches
        debiles (`WeakSet`) de la clase.
        """
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        # Nombres abstractos declarados en esta clase.
        abstracts = {nombre
                     for nombre, valor in namespace.items()
                     if getattr(valor, "__isabstractmethod__", False)}
        # Nombres abstractos heredados que siguen sin implementarse.
        for base in bases:
            for nombre in getattr(base, "__abstractmethods__", set()):
                valor = getattr(cls, nombre, None)
                if getattr(valor, "__isabstractmethod__", False):
                    abstracts.add(nombre)
        cls.__abstractmethods__ = frozenset(abstracts)
        # Registro de subclases virtuales y caches de busqueda.
        cls._abc_registry = WeakSet()
        cls._abc_cache = WeakSet()
        cls._abc_negative_cache = WeakSet()
        cls._abc_negative_cache_version = ABCMeta._abc_invalidation_counter
        return cls

    def register(cls, subclass):
        """Registra una subclase virtual de este ABC.

        Devuelve `subclass` para poder usarlo como decorador de clase.
        No permite crear ciclos de herencia ni registrar algo que no sea
        una clase.
        """
        if not isinstance(subclass, type):
            raise TypeError("Can only register classes")
        if issubclass(subclass, cls):
            return subclass  # Ya es subclase: no se hace nada
        # Se comprueba el ciclo despues de "ya es subclase" para permitir
        # X.register(X) como operacion sin efecto.
        if issubclass(cls, subclass):
            raise RuntimeError("Refusing to create an inheritance cycle")
        cls._abc_registry.add(subclass)
        ABCMeta._abc_invalidation_counter += 1  # invalida la cache negativa
        return subclass

    @staticmethod
    def _anotar_en_cache(cls_abc: Any, subclass: Any, resultado: bool) -> bool:
        """Subrutina unica: anota el resultado en la cache positiva o negativa.

        Antes cada rama de `__subclasscheck__` repetia 3 lineas (comprobar
        si es True, anadir a una cache u otra y devolver). Ahora todo pasa
        por aqui: si `resultado` es True va a `_abc_cache`; si no, a
        `_abc_negative_cache`.
        """
        if resultado:
            cls_abc._abc_cache.add(subclass)
        else:
            cls_abc._abc_negative_cache.add(subclass)
        return bool(resultado)

    def _dump_registry(cls, file=None):
        """Ayuda de depuracion: imprime el registro del ABC."""
        print(f"Class: {cls.__module__}.{cls.__qualname__}", file=file)
        print(f"Inv. counter: {get_cache_token()}", file=file)
        for nombre in cls.__dict__:
            if nombre.startswith("_abc_"):
                valor = getattr(cls, nombre)
                if isinstance(valor, WeakSet):
                    valor = set(valor)
                print(f"{nombre}: {valor!r}", file=file)

    def _abc_registry_clear(cls):
        """Vacia el registro de subclases virtuales (depuracion o pruebas)."""
        cls._abc_registry.clear()

    def _abc_caches_clear(cls):
        """Vacia la cache positiva y la negativa (depuracion o pruebas)."""
        cls._abc_cache.clear()
        cls._abc_negative_cache.clear()

    def __instancecheck__(cls, instance):
        """Sobrescribe `isinstance(instance, cls)` usando las caches."""
        try:
            subclass = instance.__class__
        except AttributeError:
            # Si la instancia no tiene __class__, se usa su tipo, igual que
            # hace isinstance() de serie.
            subclass = type(instance)
        if subclass in cls._abc_cache:
            return True
        subtype = type(instance)
        if subtype is subclass:
            # Cache negativa solo vale si el contador no cambio.
            if (cls._abc_negative_cache_version ==
                    ABCMeta._abc_invalidation_counter and
                    subclass in cls._abc_negative_cache):
                return False
            return cls.__subclasscheck__(subclass)
        # Tipo raro con __class__ distinto de type(): se comprueban ambos.
        return any(cls.__subclasscheck__(c) for c in (subclass, subtype))

    def __subclasscheck__(cls, subclass):
        """Sobrescribe `issubclass(subclass, cls)` usando las caches.

        Orden: cache positiva, cache negativa (limpiandola si quedo vieja),
        gancho `__subclasshook__`, herencia directa en el MRO, subclases
        registradas y subclases reales. Todo resultado se guarda con
        `_anotar_en_cache`.
        """
        if not isinstance(subclass, type):
            raise TypeError("issubclass() arg 1 must be a class")
        # 1. Cache positiva: ya se sabia que si.
        if subclass in cls._abc_cache:
            return True
        # 2. Cache negativa: se limpia si el contador global avanzo.
        if cls._abc_negative_cache_version < ABCMeta._abc_invalidation_counter:
            cls._abc_negative_cache = WeakSet()
            cls._abc_negative_cache_version = ABCMeta._abc_invalidation_counter
        elif subclass in cls._abc_negative_cache:
            return False
        # 3. Gancho de subclase: si responde True/False, se usa y se cachea.
        ok = cls.__subclasshook__(subclass)
        if ok is not NotImplemented:
            assert isinstance(ok, bool)
            return ABCMeta._anotar_en_cache(cls, subclass, ok)
        # 4. Herencia directa: cls aparece en el MRO de subclass.
        if cls in getattr(subclass, "__mro__", ()):
            return ABCMeta._anotar_en_cache(cls, subclass, True)
        # 5. Subclase de una clase registrada como virtual (recursivo).
        for rcls in cls._abc_registry:
            if issubclass(subclass, rcls):
                return ABCMeta._anotar_en_cache(cls, subclass, True)
        # 6. Subclase de una subclase real (recursivo).
        for scls in cls.__subclasses__():
            if issubclass(subclass, scls):
                return ABCMeta._anotar_en_cache(cls, subclass, True)
        # 7. No es subclase: se guarda en la cache negativa.
        return ABCMeta._anotar_en_cache(cls, subclass, False)


# ================================================================== constructor
# Tabla declarativa de las 9 creaciones: numero de bloque -> (clase, texto).
CREACIONES: dict[int, tuple[str, str]] = {
    1: ("CLI", "ordenes iocs, escanear, historial, vigilar, blindar"),
    2: ("CLI", "ordenes sellar, integridad, cuarentena, puerta, arranque, servicio, firma, estado, informe"),
    3: ("AplicacionCLI", "lector y despachador de ordenes"),
    4: ("TablaCompatibilidad", "tablas de compatibilidad Python 2 <-> Python 3"),
    5: ("GestorSubsistemas", "cargador perezoso de subsistemas opcionales"),
    6: ("DetectorPlataforma", "detector de plataforma y dispositivo"),
    7: ("AnalizadorMarcado", "analizador de marcado SGML/HTML"),
    8: ("MetadatosBytecode", "metadatos de opcodes del bytecode"),
    9: ("SoporteOSX", "soporte de compilacion para macOS"),
}


@resiliente
def cargar_bloque(numero: int) -> Any:
    """Importa el modulo BLK<numero>STM1 y lo devuelve, o None si falla.

    Intenta importarlo como parte del paquete (`from . import BLKx`) y, si
    no, como modulo suelto de la carpeta `stm1`.
    """
    nombre = f"BLK{numero}STM1"
    if __package__:
        try:
            return importlib.import_module(f".{nombre}", __package__)
        except ImportError:
            pass
    return importlib.import_module(nombre)


class ConsTructorBKPRCN:
    """Construye una instancia de cada uno de los 9 modulos anteriores.

    Al instanciarse:
      1. Genera un uuid unico y crea la carpeta `CNT_<UUID>` dentro de
         `raiz` (por defecto la carpeta actual).
      2. Importa BLK1STM1..BLK9STM1 e instancia la clase principal de cada
         uno (ver tabla `CREACIONES`). Si un modulo falta o falla, lo anota
         en `errores` y sigue con los demas.
      3. Escribe en la carpeta un fichero `BLKxSTM1.json` por cada modulo
         con su creacion (clase, metodos, bloque de informacion con hash
         SHA-256 y resumen), ademas de `manifiesto.json` y `bloque.json`.
    """

    def __init__(self, raiz: str | Path = ".") -> None:
        self.raiz = Path(raiz)
        # Identificador unico de esta construccion concreta.
        self.id = uuid.uuid4()
        self.nombre = f"CNT_{self.id}"
        self.carpeta = self.raiz / self.nombre
        self.modulos: dict[str, Any] = {}
        self.instancias: dict[str, Any] = {}
        self.artefactos: dict[str, Path] = {}
        self.errores: dict[str, str] = {}
        self.manifiesto: dict[str, Any] = {}
        self.construir()

    def _instanciar(self, numero: int, nombre_clase: str) -> Any:
        """Importa el bloque `numero` y crea la instancia de `nombre_clase`.

        Si algo falla guarda el motivo en `self.errores` y devuelve None,
        asi la construccion no se detiene por un bloque.
        """
        clave = f"BLK{numero}STM1"
        try:
            modulo = cargar_bloque(numero)
            if modulo is None:
                raise ImportError(f"no se pudo importar {clave}")
            self.modulos[clave] = modulo
            return getattr(modulo, nombre_clase)()
        except Exception as err:
            self.errores[clave] = f"{type(err).__name__}: {err}"
            return None

    def _info_bloque(self, modulo: Any) -> dict[str, Any]:
        """Devuelve el bloque de informacion de un modulo (hash SHA-256).

        Todos los bloques BLK1..BLK9 tienen `cadena_de_informacion()`, que
        crea la cadena con el bloque que los describe. Aqui se usa para
        guardar en la carpeta de la construccion el hash y los datos de
        esa creacion. Si el modulo no lo tiene, devuelve un diccionario
        vacio (no rompe la construccion).
        """
        fabrica = getattr(modulo, "cadena_de_informacion", None)
        if not callable(fabrica):
            return {}
        try:
            cadena = fabrica()
            bloque = cadena.ultimo()
            return {"bloque": bloque.como_diccionario(), "valida": cadena.es_valida()}
        except Exception as err:
            return {"error": f"{type(err).__name__}: {err}"}

    @staticmethod
    def _resumen_instancia(instancia: Any) -> dict[str, Any]:
        """Llama a `resumen()` o `estadisticas()` de la instancia si existe.

        Sirve para guardar en la carpeta lo que produce cada objeto: por
        ejemplo los conteos de metadatos de BLK8 o las estadisticas de la
        tabla de compatibilidad de BLK4. Si no existe o falla, {}.
        """
        for nombre in ("resumen", "estadisticas"):
            metodo = getattr(instancia, nombre, None)
            if callable(metodo):
                try:
                    resultado = metodo()
                    if isinstance(resultado, dict):
                        return {nombre: resultado}
                except Exception as err:
                    return {"error": f"{type(err).__name__}: {err}"}
        return {}

    def _artefacto(
        self, clave: str, modulo: Any, instancia: Any, nombre_clase: str, descripcion: str
    ) -> dict[str, Any]:
        """Crea el contenido del fichero `BLKxSTM1.json` de un modulo.

        Reune en un diccionario lo que crea ese modulo concreto: su clase,
        sus metodos `cmd_*`, su bloque de informacion (hash SHA-256) y su
        resumen o estadisticas. Ese diccionario se escribe en la carpeta
        `CNT_<UUID>` para que la construccion guarde las creaciones de los
        9 modulos, no solo el manifiesto.
        """
        metodos = sorted(
            nombre for nombre in dir(instancia)
            if nombre.startswith("cmd_") or nombre in ("detectar", "resumen", "estadisticas")
        ) if instancia is not None else []
        return {
            "modulo": clave,
            "clase": nombre_clase,
            "descripcion": descripcion,
            "instanciada": instancia is not None,
            "metodos": metodos,
            "info": self._info_bloque(modulo) if modulo is not None else {},
            "resumen": self._resumen_instancia(instancia) if instancia is not None else {},
            "bloque": cadena_de_informacion().ultimo().como_diccionario(),
        }

    def construir(self) -> dict[str, Any]:
        """Crea la carpeta `CNT_<UUID>`, instancia los 9 bloques y escribe
        el manifiesto, el bloque y un fichero por cada modulo. Devuelve el
        manifiesto."""
        # 1. Carpeta unica de esta construccion.
        self.carpeta.mkdir(parents=True, exist_ok=True)
        # 2. Instancias de los 9 modulos y fichero de creacion de cada uno.
        for numero, (nombre_clase, descripcion) in CREACIONES.items():
            clave = f"BLK{numero}STM1"
            instancia = self._instanciar(numero, nombre_clase)
            modulo = self.modulos.get(clave)
            if instancia is not None:
                self.instancias[clave] = instancia
            self.modulos.setdefault(clave, None)
            # Fichero con la creacion concreta de este modulo.
            artefacto = self._artefacto(clave, modulo, instancia, nombre_clase, descripcion)
            ruta_artefacto = self.carpeta / f"{clave}.json"
            ruta_artefacto.write_text(
                json.dumps(artefacto, indent=2, ensure_ascii=False, default=str),
                encoding="utf-8",
            )
            self.artefactos[clave] = ruta_artefacto
            self.manifiesto.setdefault("creaciones", {})[clave] = {
                "clase": nombre_clase,
                "descripcion": descripcion,
                "instanciada": instancia is not None,
                "error": self.errores.get(clave, ""),
                "fichero": ruta_artefacto.name,
                "hash": artefacto["info"].get("bloque", {}).get("hash", ""),
            }
        # 3. Datos del manifiesto.
        self.manifiesto.update({
            "modulo": "BLK10STM1",
            "uuid": str(self.id),
            "carpeta": self.carpeta.name,
            "fecha": datetime.now(timezone.utc).isoformat(),
            "instancias": len(self.instancias),
            "errores": dict(self.errores),
        })
        # 4. Bloque de informacion y su hash SHA-256.
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        self.bloque = {
            "bloque": bloque.como_diccionario(),
            "valida": cadena.es_valida(),
        }
        # 5. Ficheros de la carpeta.
        (self.carpeta / "manifiesto.json").write_text(
            json.dumps(self.manifiesto, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        (self.carpeta / "bloque.json").write_text(
            json.dumps(self.bloque, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return self.manifiesto

    def resumen(self) -> dict[str, Any]:
        """Devuelve un resumen corto de la construccion."""
        return {
            "nombre": self.nombre,
            "carpeta": str(self.carpeta),
            "instancias": sorted(self.instancias),
            "ficheros": sorted(p.name for p in self.carpeta.iterdir()),
            "errores": dict(self.errores),
        }

    def info(self) -> dict[str, Any]:
        """Devuelve el panel y la cadena del bloque de informacion."""
        return _info_modulo()


# ------------------------------------------------------------------ extensiones
# [NUEVO - COMENTADO POR EL MOMENTO]
# Subrutina sugerida para borrar una construccion concreta (con cuidado:
# borra la carpeta CNT_<UUID> y todo lo que contiene). Se deja comentada
# porque borra datos.
#
# def eliminar_construccion(construccion: ConsTructorBKPRCN) -> bool:
#     """Borra la carpeta de la construccion si esta dentro de su raiz."""
#     import shutil
#     if construccion.carpeta.parent != construccion.raiz:
#         return False
#     shutil.rmtree(construccion.carpeta, ignore_errors=True)
#     return True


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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK10STM1"}, HASH_GENESIS)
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
    "BLK10STM1 - ABCMeta Y CONSTRUCTOR BKPRCN",
    "",
    "QUE HACE:",
    "  ABCMeta: metaclass de clases abstractas (metodos abstractos, registro",
    "  de subclases virtuales y caches de isinstance/issubclass).",
    "  ConsTructorBKPRCN: importa los 9 modulos anteriores (BLK1..BLK9),",
    "  instancia la clase principal de cada uno y crea la carpeta CNT_<UUID>",
    "  con BLK1STM1.json..BLK9STM1.json (creacion de cada modulo),",
    "  manifiesto.json y bloque.json (hash SHA-256).",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK10STM1.py info",
    "  en codigo:  from stm1.BLK10STM1 import ConsTructorBKPRCN",
    "              c = ConsTructorBKPRCN()          # crea CNT_<UUID>",
    "              c = ConsTructorBKPRCN('salida')  # en otra carpeta",
    "              c.nombre, c.carpeta, c.instancias, c.resumen()",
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
            "modulo": "BLK10STM1",
            "descripcion": "ABCMeta completo y ConsTructorBKPRCN: instancia BLK1..BLK9 y crea CNT_<UUID>.",
            "uso": "ConsTructorBKPRCN() | python stm1/BLK10STM1.py info",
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
    """Crea el parser con la orden info."""
    parser = argparse.ArgumentParser(
        prog="BLK10STM1",
        description="ABCMeta y constructor BKPRCN.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)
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
        print(_panel_info())
        return 0
    args = parser.parse_args(argumentos)
    datos_info = _info_modulo()
    print(json.dumps(datos_info, indent=2, ensure_ascii=False) if args.json else datos_info["panel"])
    return 0


def _info_modulo() -> dict[str, Any]:
    """Devuelve el panel y la cadena del bloque de informacion sin crear carpeta."""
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


def _panel_info() -> str:
    """Devuelve solo el texto del panel de informacion."""
    return _info_modulo()["panel"]


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
