"""
BLK3STM1 - Modulo de linea de ordenes: lector y despachador de ordenes.

Este modulo construye el lector de argumentos (`argparse`), define todas las
ordenes del subsistema defensivo frente al dropper C2 (EtherHiding), conecta
cada orden con su funcion y arranca la orden elegida.

Que construye:
  - Clase `AplicacionCLI`: agrupa el parser, la configuracion de salida, el
    despacho de ordenes y el punto de entrada `main()`.
  - Subrutinas privadas que unifican la parte repetida de cada orden:
      * `_nueva_orden(...)`: crea una orden, añade `--json` y fija su funcion.
      * `_delegar(modulo, metodo)`: crea la funcion que llama al metodo
        `cmd_*` de la clase `CLI` de BLK1STM1 o BLK2STM1.
      * `_configurar_salida()`: fuerza UTF-8 cuando la salida no es consola.
  - Un bloque blockchain local que guarda la informacion del modulo y muestra
    en terminal un panel con su hash SHA-256 (orden `info`).

Se puede importar sin ejecutar nada: `main(argv)` devuelve el codigo de
retorno de la orden.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import sys  # salida de pantalla y configuracion de codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
from typing import Any, Callable  # tipos genericos para marcadores y funciones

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

# ------------------------------------------------------------------ modulos del proyecto
# BLK1STM1 y BLK2STM1 tienen la clase CLI con los metodos cmd_* que ejecutan
# cada orden. Se intentan importar como paquete y, si no, como modulos
# sueltos de la misma carpeta. Si no existen, las ordenes avisan al usarse.
_blk1: Any = None
_blk2: Any = None
try:
    from . import BLK1STM1 as _blk1, BLK2STM1 as _blk2
except ImportError:
    try:
        import BLK1STM1 as _blk1, BLK2STM1 as _blk2
    except ImportError:
        pass

BLK1STM1: Any = _blk1
BLK2STM1: Any = _blk2


def _exigir_modulo(nombre: str) -> Any:
    """Devuelve el modulo `nombre` de BLK1/BLK2 o avisa si falta.

    Evita un error poco claro cuando el usuario usa una orden y el modulo
    que la implementa todavia no existe.
    """
    modulo = {"BLK1STM1": BLK1STM1, "BLK2STM1": BLK2STM1}.get(nombre)
    if modulo is None:
        raise ImportError(
            f"Falta el modulo `{nombre}`. Debe estar en la misma carpeta que BLK3STM1."
        )
    return modulo


def _delegar(modulo: str, metodo: str) -> Callable[[argparse.Namespace], int]:
    """Subrutina que crea la funcion de una orden delegada.

    Devuelve una funcion que, al ejecutarse, toma la clase `CLI` del modulo
    indicado (`BLK1STM1` o `BLK2STM1`), llama a su metodo `metodo` con los
    argumentos de la orden y devuelve su codigo de retorno. Asi cada orden
    del parser se conecta en una sola linea y no se repite el mismo codigo.
    """

    def ejecutar(args: argparse.Namespace) -> int:
        return int(getattr(_exigir_modulo(modulo).CLI(), metodo)(args))

    return ejecutar


# ================================================================== blockchain
# Minima arquitectura tipo blockchain local para este modulo.
#
# Que construye:
#   - `Bloque`: un bloque con indice, marca de tiempo, datos, hash del bloque
#     anterior y su propio hash SHA-256. Si cambia un dato, cambia el hash.
#   - `CadenaBloques`: empieza con un bloque genesis y enlaza cada bloque
#     nuevo al anterior con `hash_previo`. `es_valida()` comprueba que la
#     cadena no fue alterada.
#   - `crear_panel()`: dibuja el panel de texto en terminal con el panel de
#     informacion y el hash SHA-256 del bloque.
#   - `cadena_de_informacion()`: crea la cadena con el bloque que describe
#     que hace este modulo y como se usa.

HASH_GENESIS = "0" * 64  # hash previo ficticio del primer bloque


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
        """Devuelve el bloque como diccionario para imprimirlo en JSON."""
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "datos": self.datos,
            "hash_previo": self.hash_previo,
            "hash": self.hash,
        }


class CadenaBloques:
    """Cadena de bloques enlazados por hash.

    Crea un bloque genesis al construirse. `agregar_bloque()` añade un bloque
    nuevo enlazado al ultimo. `es_valida()` comprueba que cada bloque
    conserve su hash y apunte al hash del bloque anterior.
    """

    def __init__(self) -> None:
        self.bloques: list[Bloque] = [
            Bloque(0, {"tipo": "genesis", "modulo": "BLK3STM1"}, HASH_GENESIS)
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


# Texto que informa que hace este modulo y como se utiliza.
TEXTO_INFO = [
    "BLK3STM1 - LECTOR Y DESPACHADOR DE ORDENES",
    "",
    "QUE HACE:",
    "  Construye el lector de argumentos (argparse) con todas las ordenes",
    "  del subsistema defensivo (iocs, escanear, historial, vigilar,",
    "  blindar, sellar, integridad, cuarentena, puerta, arranque, servicio,",
    "  firma, estado, informe, info), conecta cada orden con su metodo",
    "  cmd_* de BLK1STM1 o BLK2STM1 y ejecuta la orden elegida.",
    "",
    "COMO SE USA:",
    "  terminal:   python -m stm1.BLK3STM1 <orden> [opciones]",
    "  panel:      python -m stm1.BLK3STM1 info",
    "  en codigo:  from stm1.BLK3STM1 import main",
    "              codigo = main([\"estado\"])",
    "  ayuda:      python -m stm1.BLK3STM1 --help",
    "  codigo de retorno: el de la orden ejecutada (0 bien, 1 problemas,",
    "  2 faltan datos).",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques local.",
    "  Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_panel(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un panel de texto con bordes ASCII para la terminal.

    Parte las lineas largas para que quepan dentro del ancho indicado y
    devuelve el panel completo como un solo texto con saltos de linea.
    """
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
    """Crea una cadena con un bloque que describe este modulo.

    El bloque guarda en `datos` la descripcion y el uso del modulo. Su hash
    SHA-256 sirve como huella de esa informacion.
    """
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK3STM1",
            "descripcion": "Lector y despachador de ordenes; conecta las ordenes con BLK1STM1 y BLK2STM1.",
            "uso": "python -m stm1.BLK3STM1 <orden> | main([\"estado\"]) | orden info para este panel",
        }
    )
    return cadena


# ------------------------------------------------------------------ clase
class AplicacionCLI:
    """Aplicacion de linea de ordenes del subsistema defensivo.

    Reune en una sola clase lo que antes eran funciones sueltas
    (`construir_parser`, `_configurar_salida`, `main`) y usa subrutinas
    para no repetir el mismo codigo en cada orden del parser.
    """

    # -------------------------------------------------------------- salida
    @staticmethod
    def configurar_salida() -> None:
        """Salida UTF-8 al redirigir; en consola se respeta el codepage nativo.

        Recorre stdout y stderr. Si el flujo no es una consola y su
        codificacion no es UTF-8, la cambia a UTF-8 con reemplazo para que
        los acentos y simbolos no rompan la salida redirigida.
        """
        for flujo in (sys.stdout, sys.stderr):
            try:
                if flujo.isatty():
                    continue
                codificacion = (flujo.encoding or "").lower().replace("-", "")
                if codificacion != "utf8":
                    flujo.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    # -------------------------------------------------------------- parser
    @staticmethod
    def nueva_orden(
        sub: Any,
        nombre: str,
        ayuda: str,
        funcion: Callable[[argparse.Namespace], int],
    ) -> argparse.ArgumentParser:
        """Subrutina que crea una orden con lo minimo comun.

        Crea el subparser con su nombre y ayuda, le añade `--json` y fija
        la funcion que se ejecutara (`func`). Devuelve el subparser para que
        la orden pueda añadir sus propias opciones. Evita repetir estas tres
        lineas en cada una de las ordenes.
        """
        orden = sub.add_parser(nombre, help=ayuda)
        orden.add_argument("--json", action="store_true")
        orden.set_defaults(func=funcion)
        return orden

    def construir_parser(self) -> argparse.ArgumentParser:
        """Crea el parser principal con todas las ordenes y sus opciones.

        Usa `nueva_orden()` para las ordenes comunes y añade las opciones
        propias de cada una. Cada orden queda conectada con su metodo `cmd_*`
        mediante `_delegar()`, salvo `info` que se atiende aqui mismo.
        """
        parser = argparse.ArgumentParser(
            prog="python -m STM_HRTS.STM_DEF",
            description="Subsistema defensivo frente al dropper C2 (EtherHiding).",
        )
        sub = parser.add_subparsers(dest="orden", required=True)

        # --- ordenes de BLK1STM1 (deteccion, vigilancia y blindaje)
        self.nueva_orden(sub, "iocs", "lista los indicadores de compromiso",
                         _delegar("BLK1STM1", "cmd_iocs"))

        p = self.nueva_orden(sub, "escanear", "detecta el patron del dropper en el arbol",
                             _delegar("BLK1STM1", "cmd_escanear"))
        p.add_argument("rutas", nargs="*")

        p = self.nueva_orden(sub, "historial", "busca el dropper en el historial de commits",
                             _delegar("BLK1STM1", "cmd_historial"))
        p.add_argument("--limite", type=int, default=200, help="commits maximos por termino")

        p = self.nueva_orden(sub, "vigilar", "monitoriza conexiones salientes y procesos",
                             _delegar("BLK1STM1", "cmd_vigilar"))
        p.add_argument("--resolver", action="store_true")
        p.add_argument("--ciclos", type=int, default=1)
        p.add_argument("--intervalo", type=float, default=60.0)

        p = self.nueva_orden(sub, "blindar", "sinkhole DNS + firewall de salida",
                             _delegar("BLK1STM1", "cmd_blindar"))
        p.add_argument("--aplicar", action="store_true", help="escribe en el sistema (requiere admin)")

        # --- ordenes de BLK2STM1 (integridad, cuarentena y control)
        self.nueva_orden(sub, "sellar", "calcula y guarda el sello de integridad",
                         _delegar("BLK2STM1", "cmd_sellar"))
        self.nueva_orden(sub, "integridad", "verifica el sello de integridad",
                         _delegar("BLK2STM1", "cmd_integridad"))

        p = self.nueva_orden(sub, "cuarentena", "copia muestras a la cuarentena firmada (nunca borra)",
                             _delegar("BLK2STM1", "cmd_cuarentena"))
        p.add_argument("--ruta", action="append", default=[], help="fichero a poner en cuarentena (repetible)")
        p.add_argument("--motivo", default="", help="motivo del aislamiento")
        p.add_argument("--listar", action="store_true", help="enumera las muestras registradas")
        p.add_argument("--verificar", action="store_true", help="comprueba el SHA-256 de las copias")

        p = self.nueva_orden(sub, "puerta", "paso bloqueante para CI: escaneo + integridad + cuarentena",
                             _delegar("BLK2STM1", "cmd_puerta"))
        p.add_argument("rutas", nargs="*")

        p = self.nueva_orden(sub, "arranque", "hook fail-closed: escaneo + integridad antes de arrancar",
                             _delegar("BLK2STM1", "cmd_arranque"))
        p.add_argument("rutas", nargs="*")

        p = self.nueva_orden(sub, "servicio", "vigilancia continua de salida (servicio periodico con alertas)",
                             _delegar("BLK2STM1", "cmd_servicio"))
        p.add_argument("--ciclos", type=int, default=1, help="pasadas a ejecutar (<=0 = continuo hasta Ctrl+C)")
        p.add_argument("--intervalo", type=float, default=60.0)
        p.add_argument("--resolver", action="store_true")

        p = self.nueva_orden(sub, "firma", "verifica la firma Ed25519 del binario (o genera claves)",
                             _delegar("BLK2STM1", "cmd_firma"))
        p.add_argument("--binario", default="", help="fichero a verificar")
        p.add_argument("--firma", default="", help="firma Ed25519 en base64")
        p.add_argument("--clave", default="", help="clave publica Ed25519 en base64")
        p.add_argument("--generar", action="store_true", help="genera un par de claves nuevo")

        self.nueva_orden(sub, "estado", "panorama del blindaje y de los indicadores",
                         _delegar("BLK2STM1", "cmd_estado"))

        p = self.nueva_orden(sub, "informe", "pasada completa: detecta, vigila e integridad",
                             _delegar("BLK2STM1", "cmd_informe"))
        p.add_argument("--resolver", action="store_true")

        # --- orden propia: panel de informacion con el bloque blockchain
        self.nueva_orden(sub, "info", "muestra el panel de informacion y el hash SHA-256",
                         self.cmd_info)
        return parser

    # -------------------------------------------------------------- ordenes propias
    def cmd_info(self, args: argparse.Namespace) -> int:
        """Orden `info`: muestra el panel de informacion del modulo.

        Crea la cadena de bloques local con el bloque de informacion, toma
        su hash SHA-256 y dibuja el panel con la descripcion, el uso y el
        hash. Comprueba tambien que la cadena sea valida. Con `--json`
        devuelve el panel y la cadena completa como JSON. Devuelve siempre 0.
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
            print(json.dumps(
                {
                    "panel": panel,
                    "cadena": [b.como_diccionario() for b in cadena.bloques],
                    "valida": cadena.es_valida(),
                },
                indent=2,
                ensure_ascii=False,
            ))
        else:
            print(panel)
        return 0

    # -------------------------------------------------------------- despacho
    def ejecutar(self, args: argparse.Namespace) -> int:
        """Ejecuta la orden ya leida: llama a `args.func(args)`.

        `args.func` la fija cada orden en el parser con `nueva_orden()`.
        Devuelve el codigo de retorno de la orden como entero.
        """
        return int(args.func(args))

    def main(self, argv: list[str] | None = None) -> int:
        """Punto de entrada de la aplicacion.

        Configura la salida, lee los argumentos de `argv` (o de la linea de
        ordenes si es None) y ejecuta la orden elegida.

        Si no se pasa ninguna orden, muestra la ayuda y el panel de
        informacion y devuelve 0. Antes `argparse` daba error porque la
        orden era obligatoria. Asi el script se puede abrir sin argumentos
        sin que falle.
        """
        self.configurar_salida()
        # Si no llega `argv`, se toman los argumentos de la linea de ordenes.
        argumentos = sys.argv[1:] if argv is None else argv
        parser = self.construir_parser()
        if not argumentos:
            # Sin orden: mostrar ayuda y panel en lugar de un error.
            parser.print_help()
            print()
            self.cmd_info(argparse.Namespace(json=False))
            return 0
        args = parser.parse_args(argumentos)
        return self.ejecutar(args)

    # -------------------------------------------------------------- subrutinas futuras
    # [NUEVO - COMENTADO POR EL MOMENTO]
    # Subrutina sugerida para consultar ordenes sin ejecutarlas, por ejemplo
    # para listar todas las ordenes disponibles desde otro modulo:
    #
    # def listar_ordenes(self) -> list[str]:
    #     """Devuelve los nombres de las ordenes registradas en el parser."""
    #     parser = self.construir_parser()
    #     for accion in parser._actions:
    #         if isinstance(accion, argparse._SubParsersAction):
    #             return list(accion.choices)
    #     return []


# ------------------------------------------------------------------ funciones de modulo
def construir_parser() -> argparse.ArgumentParser:
    """Atajo de modulo: crea el parser usando `AplicacionCLI`."""
    return AplicacionCLI().construir_parser()


def main(argv: list[str] | None = None) -> int:
    """Atajo de modulo: ejecuta la aplicacion con `argv`."""
    return AplicacionCLI().main(argv)


# Este bloque solo se ejecuta cuando el archivo se lanza directamente
# (python BLK3STM1.py) o con `python -m`; al importarlo NO se ejecuta nada.
# Llama a `main()` y usa su codigo de retorno como codigo de salida del
# proceso. Si se lanza sin orden, `main()` muestra la ayuda y el panel.
if __name__ == "__main__":
    raise SystemExit(main())
