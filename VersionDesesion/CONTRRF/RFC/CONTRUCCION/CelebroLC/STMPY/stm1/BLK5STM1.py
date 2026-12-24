"""
BLK5STM1 - Cargador de subsistemas opcionales de STM.

Este modulo intenta cargar los subsistemas opcionales del sistema (RFPRMN,
IAFREE, STYLOS, RPLC, motor de voz, SelectorModelos, accesores STM_JSON y
STM_HRTS, IA local, watchdog, memoria de sesion) y helpers bajo demanda
(vault de OpenRouter, servidor blockchain, conversor de pesos, sesion p2p y
rutas STM_CH). Si un subsistema no existe, el modulo NO falla: lo anota en
el registro y sigue funcionando.

Que construye:
  - Tabla `SUBSISTEMAS`: describe cada subsistema de forma declarativa:
    rutas de importacion posibles (se prueban en orden) y nombres de sus
    atributos. Sustituye los 11 bloques try/except repetidos del original.
  - Decoradores:
      * `resiliente`: si la funcion lanza una excepcion, la anota con
        `logger.debug` y devuelve None en vez de romper.
      * `cacheado`: guarda el resultado en `self._cache` usando el nombre de
        la funcion y sus argumentos como clave. Evita repetir una
        importacion que ya se intento (haya ido bien o mal).
  - Clase `GestorSubsistemas`: unica clase con todas las funciones
    unificadas. Importa de forma perezosa (solo al pedir un subsistema),
    asi importar este modulo es rapido y sin efectos secundarios.
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import functools  # conserva el nombre y la ayuda de los metodos decorados
import hashlib  # calcula el SHA-256 del bloque de informacion
import importlib  # importa los subsistemas por su ruta en texto
import json  # imprime y ordena los datos del bloque
import logging  # registro de avisos cuando falta un subsistema
import sys  # salida de pantalla y codificacion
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

# Registro del modulo. Antes el original usaba `logger` sin definirlo.
logger = logging.getLogger("BLK5STM1")


# ------------------------------------------------------------------ decoradores
def resiliente(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: ejecuta `func` y, si lanza una excepcion, devuelve None.

    Sirve para funciones que intentan cargar algo opcional: el fallo no
    detiene el programa; solo se anota en el registro con `logger.debug`.
    Es compatible con metodos (self pasa como primer argumento).
    """

    @functools.wraps(func)
    def envoltura(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as err:
            logger.debug("%s no disponible: %s", func.__name__, err)
            return None

    return envoltura


def cacheado(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: guarda el resultado de `func` en `self._cache`.

    Usa como clave (nombre de la funcion, argumentos, kwargs ordenados).
    La segunda llamada con los mismos datos devuelve el valor guardado sin
    repetir el trabajo (por ejemplo, no vuelve a importar ni a fallar).
    Solo vale para metodos que tengan `self._cache` (un diccionario).
    """

    @functools.wraps(func)
    def envoltura(self: Any, *args: Any, **kwargs: Any) -> Any:
        clave = (func.__name__, args, tuple(sorted(kwargs.items())))
        if clave not in self._cache:
            self._cache[clave] = func(self, *args, **kwargs)
        return self._cache[clave]

    return envoltura


# ------------------------------------------------------------------ tabla de subsistemas
# Cada entrada dice:
#   "rutas": rutas de importacion que se prueban en orden (la primera que
#            funcione gana).
#   "nombres": diccionario {atributo en el modulo: nombre publico}. Si esta
#            vacio, se devuelve el modulo completo en `modulo`.
SUBSISTEMAS: dict[str, dict[str, Any]] = {
    "RFPRMN": {
        "rutas": ("RFPRMN",),
        "nombres": {},  # sin nombres: el subsistema es el modulo entero
    },
    "IAFREE": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_1.IAFREE",
            "LC.celebro.CMFG.SBSTM.IAFREE",
        ),
        "nombres": {
            "ClienteIAFree": "ClienteIAFree",
            "get_cliente_iafree": "get_cliente_iafree",
        },
    },
    "STYLOS": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_3.STYLOS",
            "LC.celebro.CMFG.SBSTM.STYLOS",
        ),
        "nombres": {
            nombre: nombre
            for nombre in (
                "ColoresLucIA",
                "EstiloTerminalLucIA",
                "Glifos",
                "badge_turno",
                "banner_bienvenida",
                "formatear_respuesta_lucia",
                "panel_ayuda_comandos",
            )
        },
    },
    "RPLC": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_2.RPLC",
            "LC.celebro.CMFG.SBSTM.RPLC",
        ),
        "nombres": {
            "get_procesador_rplc": "get_procesador_rplc",
            "reprocesar_con_metricas": "reprocesar_con_metricas",
        },
    },
    "VOZ": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_3.voice_engine",
            "LC.celebro.CMFG.SBSTM.voice_engine",
        ),
        # El original renombraba las funciones al importarlas.
        "nombres": {
            "speak": "hablar_voz",
            "cancel_speech": "cancelar_voz",
            "configurar_prosodia_juvenil": "prosodia_voz",
        },
    },
    "SELECTOR": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_2.selector_modelos",
        ),
        "nombres": {"SelectorModelos": "SelectorModelos"},
    },
    "ACCESORES": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_1.accesores",
        ),
        "nombres": {
            "GestorHRTLucIA": "GestorHRTLucIA",
            "GestorJSONLucIA": "GestorJSONLucIA",
        },
    },
    "IALOCAL": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.STM_IA.STM_Informacion.modelosIAlocal.IALOCAL",
        ),
        "nombres": {"get_gestor_ialocal": "get_gestor_ialocal"},
    },
    "WATCHDOG": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_3.watchdog",
        ),
        "nombres": {"arrancar_watchdog": "arrancar_watchdog"},
    },
    "MEMORIA": {
        "rutas": (
            "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_2.memoria_sesion",
        ),
        "nombres": {
            "MemoriaSesion": "MemoriaSesion",
            "get_memoria": "get_memoria",
        },
    },
}

# Rutas de los helpers bajo demanda (uno o dos atributos por modulo).
RUTA_VAULT = "VersionDesesion.CONTRRF.TLLDCD.src.STM_SGR.STM_CNX.vault_openrouter"
RUTA_BLOCKCHAIN = "VersionDesesion.CONTRRF.TLLDCD.src.STM_BKCH.stm_bkch1.BKSVCB"
RUTA_PESOS = "STM_BKCH.compat_local"
RUTA_SESION = "VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_1"
RUTA_STMCH = "STM_CH.rutas"


# ================================================================== clase principal
class GestorSubsistemas:
    """Carga perezosa y unificada de los subsistemas opcionales.

    Antes cada subsistema tenia su propio bloque try/except con variables
    sueltas (`IAFREE`, `STYLOS`, etc.). Ahora todo pasa por:
      - `importar(ruta)`: importa un modulo una vez (cacheado y resiliente).
      - `cargar(nombre)`: devuelve si el subsistema esta disponible, su
        modulo, el motivo del fallo si lo hay y un diccionario `valores` con
        sus atributos publicos.
      - `_simbolo(ruta, nombre)`: obtiene un atributo concreto de un modulo
        (para los helpers bajo demanda).
      - Metodos concretos: `init_stmch_rutas`, `limpiar_rutas_stmch`,
        `get_openrouter_vault_key`, `confirmar_vault_openrouter`,
        `registrar_key_vault_openrouter`, `obtener_componentes_blockchain`,
        `obtener_conversor_pesos_blockchain`, `instanciar_sesion_p2p`.
      - `resumen()`: estado de disponibilidad de todos los subsistemas.
      - `info()`: panel de informacion con el bloque blockchain.
    """

    def __init__(self) -> None:
        # Cache compartida por los metodos decorados con `@cacheado`.
        self._cache: dict[Any, Any] = {}

    # ---------------------------------------------------------- carga generica
    @cacheado
    @resiliente
    def importar(self, ruta: str) -> Any:
        """Importa el modulo `ruta` y lo devuelve, o None si no existe.

        El resultado (modulo o None) queda en cache: no se repite una
        importacion fallida.
        """
        try:
            return importlib.import_module(ruta)
        except Exception as err:
            logger.debug("Importacion no disponible (%s): %s", ruta, err)
            return None

    @cacheado
    @resiliente
    def cargar(self, nombre: str) -> dict[str, Any]:
        """Carga el subsistema `nombre` de la tabla `SUBSISTEMAS`.

        Devuelve:
            {"disponible": bool, "modulo": modulo o None, "motivo": texto,
             "valores": {nombre_publico: valor}}
        Prueba las rutas en orden. Si encuentra el modulo pero le falta
        algun atributo, prueba la siguiente ruta y anota el motivo.
        """
        regla = SUBSISTEMAS[nombre]
        motivo = ""
        for ruta in regla["rutas"]:
            modulo = self.importar(ruta)
            if modulo is None:
                motivo = f"no se encontro {ruta}"
                continue
            nombres: dict[str, str] = regla["nombres"]
            if not nombres:
                # El subsistema es el modulo completo.
                return {"disponible": True, "modulo": modulo, "motivo": "", "valores": {}}
            try:
                valores = {publico: getattr(modulo, attr)
                           for attr, publico in nombres.items()}
            except AttributeError as err:
                motivo = f"{ruta}: {err}"
                continue
            return {"disponible": True, "modulo": modulo, "motivo": "", "valores": valores}
        return {"disponible": False, "modulo": None, "motivo": motivo, "valores": {}}

    @cacheado
    @resiliente
    def _simbolo(self, ruta: str, nombre: str) -> Any:
        """Obtiene el atributo `nombre` del modulo `ruta` o None si falla."""
        modulo = importlib.import_module(ruta)
        return getattr(modulo, nombre)

    # ---------------------------------------------------------- STM_CH
    def init_stmch_rutas(self) -> bool:
        """Inicializa las rutas STM_CH. Devuelve True si se pudo."""
        iniciar = self._simbolo(RUTA_STMCH, "inicializar")
        if iniciar is None:
            return False
        try:
            iniciar()
            return True
        except Exception as err:
            logger.debug("STM_CH.rutas.inicializar fallo: %s", err)
            return False

    def limpiar_rutas_stmch(self) -> dict[str, Any]:
        """Limpia las rutas STM_CH. Devuelve el resultado o {'borrados': 0}."""
        limpiar = self._simbolo(RUTA_STMCH, "limpiar")
        if limpiar is None:
            return {"borrados": 0}
        try:
            return limpiar()
        except Exception as err:
            logger.debug("Error limpiando STM_CH: %s", err)
            return {"borrados": 0}

    # ---------------------------------------------------------- vault OpenRouter
    def get_openrouter_vault_key(self) -> str:
        """Devuelve la clave de OpenRouter desde el vault, o '' si no hay."""
        obtener = self._simbolo(RUTA_VAULT, "obtener_key")
        if obtener is None:
            return ""
        try:
            return obtener() or ""
        except Exception as err:
            logger.debug("vault_openrouter.obtener_key fallo: %s", err)
            return ""

    def confirmar_vault_openrouter(self) -> None:
        """Confirma la conexion con el vault de OpenRouter (si existe)."""
        confirmar = self._simbolo(RUTA_VAULT, "confirmar_conexion")
        if confirmar is None:
            return
        try:
            confirmar()
        except Exception as err:
            logger.debug("vault_openrouter.confirmar_conexion fallo: %s", err)

    def registrar_key_vault_openrouter(self) -> None:
        """Pide registrar la clave de usuario en el vault de OpenRouter.

        Antes un fallo aqui subia como excepcion; ahora se anota y se sigue.
        """
        registrar = self._simbolo(RUTA_VAULT, "registrar_key_usuario")
        if registrar is None:
            return
        try:
            registrar()
        except Exception as err:
            logger.debug("vault_openrouter.registrar_key_usuario fallo: %s", err)

    # ---------------------------------------------------------- blockchain y p2p
    def obtener_componentes_blockchain(self) -> tuple[Any, Any]:
        """Devuelve (get_blockchain_server, iniciar_servidor_blockchain).

        Si el modulo no existe devuelve (None, None).
        """
        modulo = self.importar(RUTA_BLOCKCHAIN)
        if modulo is None:
            return None, None
        try:
            return modulo.get_blockchain_server, modulo.iniciar_servidor_blockchain
        except AttributeError as err:
            logger.debug("BKSVCB incompleto: %s", err)
            return None, None

    def obtener_conversor_pesos_blockchain(self) -> Any:
        """Devuelve el conversor de pesos blockchain o None."""
        obtener = self._simbolo(RUTA_PESOS, "get_conversor_pesos")
        if obtener is None:
            return None
        try:
            return obtener()
        except Exception as err:
            logger.debug("get_conversor_pesos fallo: %s", err)
            return None

    def instanciar_sesion_p2p(self) -> Any:
        """Crea y devuelve una sesion p2p nueva, o None si falta el modulo."""
        obtener_clase = self._simbolo(RUTA_SESION, "obtener_clase_sesion")
        if obtener_clase is None:
            return None
        try:
            return obtener_clase()()
        except Exception as err:
            logger.debug("obtener_clase_sesion fallo: %s", err)
            return None

    # ---------------------------------------------------------- resumen
    def resumen(self) -> dict[str, dict[str, Any]]:
        """Devuelve el estado de cada subsistema: disponible y motivo."""
        estados: dict[str, dict[str, Any]] = {}
        for nombre in SUBSISTEMAS:
            resultado = self.cargar(nombre)
            estados[nombre] = {
                "disponible": resultado["disponible"],
                "motivo": resultado["motivo"],
            }
        return estados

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


# Gestor compartido por defecto (se crea vacio; carga solo al pedir algo).
_gestor_global: GestorSubsistemas | None = None


def obtener_gestor() -> GestorSubsistemas:
    """Devuelve el gestor unico del modulo (lo crea la primera vez)."""
    global _gestor_global
    if _gestor_global is None:
        _gestor_global = GestorSubsistemas()
    return _gestor_global


# ------------------------------------------------------------------ compatibilidad
# [NUEVO - COMENTADO POR EL MOMENTO]
# Los nombres antiguos de nivel de modulo (RFPRMN_DISPONIBLE, hablar_voz,
# GestorJSONLucIA, etc.) ya no se crean al importar. Si otro codigo los
# necesita, se pueden recuperar con funciones cortas como estas:
#
# def hablar_voz(texto: str) -> Any:
#     """Atajo: usa el gestor unico para hablar con voz juvenil."""
#     hablar = obtener_gestor().cargar("VOZ")["valores"].get("hablar_voz")
#     return hablar(texto) if hablar else None
#
# def get_openrouter_vault_key() -> str:
#     """Atajo: clave de OpenRouter desde el vault."""
#     return obtener_gestor().get_openrouter_vault_key()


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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK5STM1"}, HASH_GENESIS)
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
    "BLK5STM1 - CARGADOR DE SUBSISTEMAS OPCIONALES",
    "",
    "QUE HACE:",
    "  Carga subsistemas opcionales (RFPRMN, IAFREE, STYLOS, RPLC, voz,",
    "  SelectorModelos, accesores, IALOCAL, watchdog, memoria) y helpers",
    "  (vault OpenRouter, blockchain, conversor de pesos, sesion p2p,",
    "  rutas STM_CH). Si algo falta, no falla: lo anota y sigue.",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK5STM1.py info",
    "              python stm1/BLK5STM1.py resumen",
    "  en codigo:  from stm1.BLK5STM1 import GestorSubsistemas",
    "              g = GestorSubsistemas()",
    "              g.cargar('STYLOS')        -> disponible / valores",
    "              g.resumen()               -> estado de cada subsistema",
    "              g.init_stmch_rutas()      -> True/False",
    "  gestor:     obtener_gestor() devuelve el gestor unico del modulo.",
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
            "modulo": "BLK5STM1",
            "descripcion": "Cargador perezoso de subsistemas opcionales; clase GestorSubsistemas con decoradores resiliente y cacheado.",
            "uso": "from stm1.BLK5STM1 import GestorSubsistemas | python stm1/BLK5STM1.py info",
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
    """Crea el parser con las ordenes: info y resumen."""
    parser = argparse.ArgumentParser(
        prog="BLK5STM1",
        description="Cargador de subsistemas opcionales de STM.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")

    p = sub.add_parser("resumen", help="muestra la disponibilidad de cada subsistema")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="resumen")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        print(obtener_gestor().info()["panel"])
        return 0
    args = parser.parse_args(argumentos)
    if args.orden == "info":
        datos = obtener_gestor().info()
        if args.json:
            print(json.dumps(datos, indent=2, ensure_ascii=False))
        else:
            print(datos["panel"])
        return 0
    estados = obtener_gestor().resumen()
    if args.json:
        print(json.dumps(estados, indent=2, ensure_ascii=False))
    else:
        for nombre, estado in estados.items():
            marca = "OK" if estado["disponible"] else "--"
            print(f"[{marca}] {nombre:<10} {estado['motivo']}")
    return 0


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())