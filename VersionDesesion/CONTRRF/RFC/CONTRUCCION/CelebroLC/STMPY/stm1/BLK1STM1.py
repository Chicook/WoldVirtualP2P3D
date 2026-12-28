"""
BLK1STM1 - Modulo de linea de ordenes (CLI) del sistema de defensa.

Este modulo recibe las ordenes del usuario (iocs, escanear, historial,
vigilar, blindar), llama al motor de defensa y presenta el resultado por
pantalla. Cada orden se implementa como un metodo de la clase CLI y todas
comparten la misma logica de salida (texto o JSON) y el mismo codigo de
retorno.

Codigo de retorno comun:
    0 -> la orden termino bien (o no encontro nada).
    1 -> la orden encontro hallazgos o alertas.

Se puede importar sin ejecutar nada: solo define la clase `CLI`.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 de cada bloque
import json  # imprime los datos en formato JSON
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas en el recuadro de informacion
from datetime import datetime, timezone  # marca de tiempo de cada bloque
from pathlib import Path  # convierte textos en rutas de archivo
from typing import Any  # tipo generico para los marcadores temporales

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
    setattr(_sys, "_chpy_registrado", True)

# ------------------------------------------------------------------ modulos del proyecto
# [TEMPORAL] Los modulos siguientes todavia no existen en este arbol de
# archivos. Cuando existan, descomenta cada linea y borra su marcador
# temporal de abajo:
#
# from . import iocs      # fuente de indicadores (direcciones, dominios, patrones)
# from . import blindaje  # aplica el blindaje (hosts y firewall) y dice si hay admin
# from .motor import MotorDefensa, informe_a_diccionario
#
# Mientras tanto se usan marcadores vacios tipados como `Any` para que el
# archivo se pueda importar y el editor no marque variables sin definir.

iocs: Any = None
blindaje: Any = None
informe_a_diccionario: Any = None


class MotorDefensa:  # [TEMPORAL] marcador hasta que exista el motor real
    """Sustituto temporal de la clase `MotorDefensa` del modulo `.motor`.

    No hace nada: avisa con un error claro si alguien intenta usarla antes
    de que el motor real exista.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise ImportError(
            "MotorDefensa no existe todavia. "
            "Descomenta el import de `.motor` cuando el modulo este listo."
        )


def _exigir(nombre: str, valor: Any) -> Any:
    """Devuelve `valor` o lanza un error claro si el modulo falta.

    Sirve para que las ordenes avisen que falta un modulo del proyecto en
    lugar de fallar con un error poco claro por usar un marcador vacio.
    """
    if valor is None:
        raise ImportError(
            f"Falta el modulo `{nombre}`. "
            "Descomenta su import cuando exista en el proyecto."
        )
    return valor


# Carpeta por defecto que se escanea cuando no se indican rutas.
# Ajusta esta ruta cuando el proyecto tenga una carpeta de codigo fija.
SRC_DIR = Path(".")


# ================================================================== blockchain
# Minima arquitectura tipo blockchain para este modulo.
#
# Que construye:
#   - `Bloque`: un bloque con indice, marca de tiempo, datos, hash del bloque
#     anterior y su propio hash SHA-256. Si cambia un dato, cambia el hash.
#   - `CadenaBloques`: una cadena de bloques. Empieza con un bloque genesis y
#     cada bloque nuevo se enlaza al anterior con `hash_previo`. `es_valida()`
#     recorre la cadena y comprueba que ningun bloque fue alterado.
#   - `cadena_de_informacion()`: crea una cadena con un bloque que describe
#     que hace este modulo y como se usa.
#   - `crear_recuadro()`: dibuja un recuadro de texto en consola con esa
#     informacion y con el hash del bloque.

HASH_GENESIS = "0" * 64  # hash previo ficticio del primer bloque


class Bloque:
    """Un bloque de la cadena con su huella SHA-256.

    `calcular_hash()` junta indice, marca de tiempo, datos y hash previo en
    un texto JSON ordenado, lo codifica en UTF-8 y saca su SHA-256 en
    hexadecimal. Cualquier cambio en esos campos produce otro hash.
    """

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
        """Devuelve el bloque como diccionario para poder imprimirlo en JSON."""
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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK1STM1"}, HASH_GENESIS)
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
            # El hash guardado debe coincidir con el recalculado.
            if bloque.calcular_hash() != bloque.hash:
                return False
            # Cada bloque debe apuntar al hash del anterior.
            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:
                return False
        return True


# Texto que informa que hace el modulo y como se utiliza.
TEXTO_INFO = [
    "BLK1STM1 - MODULO DE LINEA DE ORDENES DE DEFENSA",
    "",
    "QUE HACE:",
    "  Recibe ordenes (iocs, escanear, historial, vigilar, blindar),",
    "  llama al motor de defensa y muestra el resultado en texto o JSON.",
    "  Cada orden es un metodo de la clase CLI.",
    "",
    "COMO SE USA:",
    "  importar:   from stm1.BLK1STM1 import CLI",
    "  ordenes:    CLI().cmd_iocs(args)",
    "              CLI().cmd_escanear(args)",
    "              CLI().cmd_historial(args)",
    "              CLI().cmd_vigilar(args)",
    "              CLI().cmd_blindar(args)",
    "  info:       CLI().cmd_info(args)  (muestra este recuadro)",
    "  codigo de retorno: 0 si todo va bien, 1 si hay hallazgos o alertas.",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques tipo",
    "  blockchain. Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_recuadro(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un recuadro de texto con bordes ASCII.

    Parte las lineas largas para que quepan dentro del ancho indicado y
    devuelve el recuadro completo como un solo texto con saltos de linea.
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


# Nombre unificado con los bloques nuevos (BLK3..BLK10): `crear_panel` hace
# lo mismo que `crear_recuadro`. Se dejan los dos nombres por compatibilidad.
crear_panel = crear_recuadro


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo.

    El bloque guarda en `datos` la descripcion y el uso del modulo. Su hash
    SHA-256 sirve como huella de esa informacion.
    """
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK1STM1",
            "descripcion": "Linea de ordenes de defensa basada en la clase CLI.",
            "uso": "CLI().cmd_iocs / cmd_escanear / cmd_historial / cmd_vigilar / cmd_blindar",
        }
    )
    return cadena

# ------------------------------------------------------------------ clase

class CLI:
    """Agrupa todas las ordenes de la CLI y su salida en un solo objeto.

    Antes cada orden era una funcion suelta (`_cmd_iocs`, `_cmd_escanear`,
    etc.) y cada una repetia el codigo de imprimir en JSON o texto y de
    decidir el codigo de retorno. Aqui ese codigo repetido vive en un solo
    lugar (`imprimir` y `_reportar`) para que todas las ordenes se comporten
    igual.
    """

    # -------------------------------------------------------------- salida
    def imprimir(self, datos: object, como_json: bool) -> None:
        """Muestra `datos` en pantalla.

        Si `como_json` es True los imprime como JSON con sangria para que
        se puedan leer o procesar por otra herramienta. Si es False los
        imprime como texto normal (cadena o diccionario).
        """
        if como_json:
            print(json.dumps(datos, indent=2, ensure_ascii=False))
        else:
            print(datos)

    def _reportar(
        self,
        informe: Any,
        args: argparse.Namespace,
        atributo: str,
        etiqueta: str,
        con_veredicto: bool = True,
    ) -> int:
        """Salida comun para las ordenes que devuelven un informe.

        Unifica lo que antes estaba repetido en `_cmd_escanear`,
        `_cmd_historial` y `_cmd_vigilar`:
          - Si `args.json` esta activo, imprime el informe completo como JSON.
          - Si no, imprime cada elemento con su metodo `como_texto()` y al
            final un resumen con el total y la etiqueta.
        Devuelve el codigo de retorno: 1 si hay elementos, 0 si no hay.
        """
        # El informe puede traer hallazgos (escaneo, historial) o alertas
        # (vigilancia). `atributo` dice cual de las dos listas se usa.
        elementos = getattr(informe, atributo)
        if args.json:
            convertir = _exigir("informe_a_diccionario", informe_a_diccionario)
            self.imprimir(convertir(informe), True)
        else:
            for elemento in elementos:
                print(elemento.como_texto())
            if con_veredicto:
                print(f"\n{len(elementos)} {etiqueta} | veredicto: {informe.veredicto()}")
            else:
                print(f"\n{len(elementos)} {etiqueta}")
        return 0 if not elementos else 1

    # -------------------------------------------------------------- ordenes
    def cmd_iocs(self, args: argparse.Namespace) -> int:
        """Orden `iocs`: muestra los indicadores que usa el motor.

        Reune en un diccionario las listas de carteras C2, dominios, sufijos
        RPC, patrones de texto, patrones de comando y nombres de camuflaje.
        Con `--json` imprime ese diccionario como JSON. Sin `--json` muestra
        un resumen legible con las listas y los conteos.
        """
        datos_iocs = _exigir("iocs", iocs)
        datos = {
            "carteras_c2": list(datos_iocs.DIRECCIONES_C2),
            "dominios_c2": list(datos_iocs.DOMINIOS_C2),
            "sufijos_rpc": list(datos_iocs.SUFIJOS_RPC),
            "patrones": [
                {"id": p.id, "severidad": p.severidad, "descripcion": p.descripcion}
                for p in datos_iocs.PATRONES
            ],
            "patrones_comando": [
                {"id": id_, "descripcion": desc}
                for id_, _, desc in datos_iocs.PATRONES_COMANDO
            ],
            "nombres_camuflaje": list(datos_iocs.NOMBRES_CAMUFLAJE),
        }
        if args.json:
            self.imprimir(datos, True)
            return 0
        print(f"Carteras C2: {', '.join(datos['carteras_c2'])}")
        print(f"Dominios C2 : {', '.join(datos['dominios_c2'])}")
        print(f"RPC publicos: {', '.join(datos['sufijos_rpc'])}")
        print(f"Patrones    : {len(datos['patrones'])} de texto, {len(datos['patrones_comando'])} de comando")
        print(f"Camuflaje   : {', '.join(datos['nombres_camuflaje'])}")
        return 0

    def cmd_escanear(self, args: argparse.Namespace) -> int:
        """Orden `escanear`: busca amenazas en archivos.

        Usa las rutas indicadas por el usuario o, si no hay, la carpeta por
        defecto `SRC_DIR`. Crea un `MotorDefensa` apuntando a esas raices,
        escanea y pasa el informe a `_reportar`, que imprime y devuelve el
        codigo de retorno (1 si hay hallazgos).
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        raices = [Path(r) for r in args.rutas] if args.rutas else [SRC_DIR]
        informe = motor(raices).escanear(raices)
        return self._reportar(informe, args, "hallazgos", "hallazgos")

    def cmd_historial(self, args: argparse.Namespace) -> int:
        """Orden `historial`: revisa el historial del sistema.

        Escanea el historial con el limite indicado (`args.limite`) y pasa
        el informe a `_reportar`, que imprime y devuelve el codigo de
        retorno (1 si hay hallazgos).
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        informe = motor().escanear_historial(limite=args.limite)
        return self._reportar(informe, args, "hallazgos", "hallazgos en el historial")

    def cmd_vigilar(self, args: argparse.Namespace) -> int:
        """Orden `vigilar`: vigila el trafico de red.

        Ejecuta la vigilancia con la resolucion, los ciclos y el intervalo
        que dio el usuario. Pasa el informe a `_reportar` indicando que la
        lista a mostrar son las alertas y que no se muestra veredicto.
        Devuelve 1 si hay alertas, 0 si no hay.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        informe = motor().vigilar(
            resolver=args.resolver, ciclos=args.ciclos, intervalo=args.intervalo
        )
        return self._reportar(informe, args, "alertas", "alertas de red", con_veredicto=False)

    def cmd_blindar(self, args: argparse.Namespace) -> int:
        """Orden `blindar`: prepara o aplica el blindaje del equipo.

        Llama al motor con `args.aplicar`. Con `aplicar=False` solo simula:
        muestra el plan de hosts y cuantas reglas de firewall se aplicarian.
        Con `aplicar=True` aplica el blindaje y cuenta las reglas ejecutadas.
        Si el usuario pidio JSON, lo imprime tal cual. Devuelve siempre 0.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        modulo_blindaje = _exigir("blindaje", blindaje)
        resultado = motor().blindar(aplicar=args.aplicar)
        if args.json:
            self.imprimir(resultado, True)
        else:
            sinkhole = resultado["sinkhole"]
            firewall = resultado["firewall"]
            modo = "APLICADO" if (sinkhole.get("aplicado") or firewall.get("aplicado")) else "SIMULADO"
            print(f"Blindaje {modo} (admin: {modulo_blindaje.es_admin()})")
            print(f"  hosts       : {sinkhole['ruta']}  ({len(sinkhole['dominios'])} dominios)")
            if sinkhole.get("error"):
                print(f"  aviso       : {sinkhole['error']}")
            if not args.aplicar:
                print("  plan hosts  :")
                for linea in sinkhole["lineas"]:
                    print(f"    {linea}")
                print(f"  reglas firewall previstas: {len(firewall['comandos'])}")
            else:
                print(f"  firewall    : {len(firewall.get('ejecutados', []))} reglas ejecutadas")
        return 0

    def cmd_info(self, args: argparse.Namespace) -> int:
        """Orden `info`: muestra el recuadro de informacion del modulo.

        Crea la cadena de bloques con el bloque de informacion, toma su hash
        SHA-256 y dibuja el recuadro con la descripcion, el uso y el hash.
        Comprueba ademas que la cadena sea valida. Con `--json` devuelve el
        recuadro y la cadena completa como JSON. Devuelve siempre 0.
        """
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        recuadro = crear_recuadro(lineas)
        if args.json:
            self.imprimir(
                {
                    "recuadro": recuadro,
                    "cadena": [b.como_diccionario() for b in cadena.bloques],
                    "valida": cadena.es_valida(),
                },
                True,
            )
        else:
            print(recuadro)
        return 0

# ------------------------------------------------------------------ arranque
# Punto de entrada de la linea de ordenes. Cada orden queda conectada con
# su metodo `cmd_*` de la clase CLI mediante `set_defaults(func=...)`.

def configurar_salida() -> None:
    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                reconstruir = getattr(flujo, "reconfigure", None)
                if callable(reconstruir):
                    reconstruir(encoding="utf-8", errors="replace")
        except Exception:
            pass


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: iocs, escanear, historial, vigilar,
    blindar e info. Devuelve el parser listo para `parse_args`."""
    cli = CLI()
    parser = argparse.ArgumentParser(
        prog="BLK1STM1",
        description="Linea de ordenes del sistema de defensa.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("iocs", help="lista los indicadores de compromiso")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_iocs)

    p = sub.add_parser("escanear", help="busca amenazas en archivos")
    p.add_argument("rutas", nargs="*")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_escanear)

    p = sub.add_parser("historial", help="revisa el historial del sistema")
    p.add_argument("--limite", type=int, default=200)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_historial)

    p = sub.add_parser("vigilar", help="vigila el trafico de red")
    p.add_argument("--resolver", action="store_true")
    p.add_argument("--ciclos", type=int, default=1)
    p.add_argument("--intervalo", type=float, default=60.0)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_vigilar)

    p = sub.add_parser("blindar", help="prepara o aplica el blindaje")
    p.add_argument("--aplicar", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_blindar)

    p = sub.add_parser("info", help="muestra el recuadro de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_info)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el bloque de
    informacion (recuadro con el hash SHA-256) y devuelve 0."""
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
