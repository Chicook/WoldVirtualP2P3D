"""
BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.

Que hace:
  - Conserva la estructura del codigo original de avisos (lista `filters`,
    `defaultaction`, `onceregistry`, contextos y funciones de mostrar y
    formatear avisos) pero la reorganiza en una clase principal:
    `GestorAvisos`.
  - Dentro de `GestorAvisos` hay una clase anidada `Contexto` con la
    subrutina `registrar()` (guarda el aviso y lo escribe en disco). Las
    funciones sueltas del modulo original (`_get_context`, `_set_context`,
    `_get_filters`, `showwarning`, `formatwarning`, etc.) quedan unificadas
    como metodos de `GestorAvisos` y de `Contexto`.
  - Cada aviso que se registra crea un fichero JSON en la carpeta de
    ejecucion `ConsTructorBKPRCN/ctrmd`. Al cerrar la sesion, antes de
    borrar lo creado en `ctrmd`, se entrena la neurona principal
    (`BKLC.NeuronaPrincipal`); despues `ctrmd` queda vacia.
  - Incluye el bloque blockchain local (SHA-256), el panel de informacion
    y la linea de ordenes (`info`, `avisar`, `filtros`).

Uso en terminal:
    python stm2/BLK1STM2.py                 -> panel con el hash SHA-256
    python stm2/BLK1STM2.py info            -> panel de informacion
    python stm2/BLK1STM2.py avisar --mensaje "hola"
    python stm2/BLK1STM2.py avisar --mensaje "hola" --accion ignore --json

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import contextlib  # contextmanager para catch_warnings
import hashlib  # calcula el SHA-256 de cada bloque
import json  # imprime y guarda datos en JSON
import re  # compila los patrones de los filtros de avisos
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
import threading  # candado para cambiar la lista de filtros
from datetime import datetime, timezone  # marca de tiempo de bloques y avisos
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any, Iterator  # tipos genericos

# ------------------------------------------------------------------ cache pyc
# Los .pyc del proyecto no se guardan en __pycache__ junto al codigo: se
# guardan en ConsTructorBKPRCN/CHPY mientras el programa se ejecuta y se
# borran al terminar (la carpeta queda vacia).
import atexit as _atexit, shutil as _shutil, sys as _sys
from pathlib import Path as _Path

_BASE = _Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name in ("stm1", "stm2") else _BASE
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
        for _sobrante in (
            _RAIZ / "__pycache__",
            _RAIZ / "stm1" / "__pycache__",
            _RAIZ / "stm2" / "__pycache__",
        ):
            _shutil.rmtree(_sobrante, ignore_errors=True)

    _atexit.register(_limpiar_chpy)
    setattr(_sys, "_chpy_registrado", True)

# Carpeta de ejecucion donde se guardan los avisos registrados.
_CTRMD = _RAIZ / "ConsTructorBKPRCN" / "ctrmd"


def _guardar_en_ctrmd(datos: dict[str, Any]) -> Path:
    """Crea `ConsTructorBKPRCN/ctrmd` y guarda un aviso como JSON.

    La primera vez que se guarda algo en `ctrmd` se registra la limpieza de
    cierre de sesion (`_cerrar_ctrmd`), que entrena la neurona principal y
    vacia la carpeta.
    """
    _CTRMD.mkdir(parents=True, exist_ok=True)
    if not getattr(_sys, "_ctrmd_registrado", False):
        _atexit.register(_cerrar_ctrmd)
        setattr(_sys, "_ctrmd_registrado", True)
    # Numero de orden del aviso dentro de esta ejecucion.
    numero = len(list(_CTRMD.glob("aviso_*.json")))
    ruta = _CTRMD / f"aviso_{numero:04d}.json"
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta


def _cerrar_ctrmd() -> None:
    """Cierre de sesion: entrena la neurona principal y vacia `ctrmd`.

    Primero entrena `NeuronaPrincipal` de BKLC (como pide el sistema) y
    despues borra todo lo creado en `ConsTructorBKPRCN/ctrmd`, dejando la
    carpeta vacia. Si falla el entrenamiento, la limpieza se hace igual.
    """
    try:
        if str(_RAIZ) not in _sys.path:
            _sys.path.insert(0, str(_RAIZ))
        from BKLC import NeuronaPrincipal  # import perezoso para evitar ciclos

        neurona = NeuronaPrincipal()
        neurona.entrenar()
        # Los limpiadores registrados durante el entrenamiento pueden no
        # ejecutarse cuando se registran dentro de otro atexit: se borran
        # aqui de forma explicita los pesos y las neuronas de PSNRLS.
        neurona.borrar_pesos()
        NeuronaPrincipal.limpiar_psnrls()
    except Exception:
        pass  # la limpieza de ctrmd debe ocurrir aunque falle el entrenamiento
    finally:
        if _CTRMD.is_dir():
            for hijo in list(_CTRMD.iterdir()):
                if hijo.is_dir():
                    _shutil.rmtree(hijo, ignore_errors=True)
                else:
                    try:
                        hijo.unlink()
                    except OSError:
                        pass


# ================================================================== blockchain
# Minima arquitectura tipo blockchain para este modulo.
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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK1STM2"}, HASH_GENESIS)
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


# Texto que informa que hace el modulo y como se utiliza.
TEXTO_INFO = [
    "BLK1STM2 - GESTOR DE AVISOS (WARNINGS) DEL SISTEMA STM",
    "",
    "QUE HACE:",
    "  Recibe avisos con categoria (UserWarning, Warning, etc.) y decide",
    "  si se muestran, se ignoran o se convierten en error segun los",
    "  filtros. Cada aviso que se registra se guarda como JSON en",
    "  ConsTructorBKPRCN/ctrmd durante la ejecucion; al cerrar la sesion",
    "  se entrena NeuronaPrincipal y se vacia ctrmd.",
    "",
    "ESTRUCTURA:",
    "  - GestorAvisos: clase principal.",
    "  - GestorAvisos.Contexto: clase anidada con la subrutina registrar().",
    "  - GestorAvisos.Aviso: registro de un aviso (texto, categoria, origen).",
    "  - Metodos unificados: avisar, simplefilter, filterwarnings,",
    "    mostrar_aviso, formatear_aviso, catch_warnings.",
    "",
    "COMO SE USA:",
    "  importar: from stm2.BLK1STM2 import GestorAvisos",
    "  en codigo: GestorAvisos().avisar('mensaje')",
    "  info:     python stm2/BLK1STM2.py info",
    "  avisar:   python stm2/BLK1STM2.py avisar --mensaje 'hola'",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques tipo",
    "  blockchain. Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_recuadro(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un recuadro de texto con bordes ASCII."""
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


# Nombre unificado con los demas modulos del proyecto.
crear_panel = crear_recuadro


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo."""
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK1STM2",
            "descripcion": "Gestor de avisos con filtros, contextos y registro en ctrmd.",
            "uso": "GestorAvisos().avisar / simplefilter / filterwarnings / catch_warnings",
        }
    )
    return cadena


# ================================================================== clase principal
class GestorAvisos:
    """Clase principal del modulo: gestor de avisos con filtros y contextos.

    Unifica en un solo objeto lo que en el codigo original eran funciones
    sueltas (`_get_context`, `_get_filters`, `showwarning`, `formatwarning`,
    `warn`, etc.) y anida dos clases:
      - `Aviso`: el registro de un aviso (sustituye a WarningMessage).
      - `Contexto`: filtros activos, modo captura y la subrutina
        `registrar()` que guarda el aviso y lo escribe en `ctrmd`.
    """

    # Accion que se aplica cuando ningun filtro coincide.
    defaultaction = "default"

    def __init__(self) -> None:
        # Lista de filtros: (accion, regex_mensaje, categoria, regex_modulo, linea)
        self.filters: list[tuple[str, Any, Any, Any, int]] = []
        self._lock = threading.RLock()  # protege los cambios de filtros
        self._filters_version = 1  # sube cada vez que cambian los filtros
        # Avisos ya mostrados para la accion "once".
        self.onceregistry: dict[tuple[str, str, str, int], Any] = {}
        # Contexto activo (los catch_warnings lo sustituyen por una copia).
        self._contexto = self.Contexto(self)

    # -------------------------------------------------------------- clase anidada 1
    class Aviso:
        """Registro de un aviso: mensaje, categoria, fichero y linea."""

        def __init__(
            self,
            message: Any,
            category: type[Warning],
            filename: str,
            lineno: int,
            file: Any = None,
            line: str | None = None,
        ) -> None:
            self.message = message
            self.category = category
            self.filename = filename
            self.lineno = lineno
            self.file = file
            self.line = line

        def formatear(self) -> str:
            """Devuelve el aviso como texto: fichero:linea: Categoria: mensaje."""
            texto = f"{self.filename}:{self.lineno}: {self.category.__name__}: {self.message}\n"
            if self.line:
                texto += f"  {self.line.strip()}\n"
            return texto

        def como_diccionario(self) -> dict[str, Any]:
            """Devuelve el aviso como diccionario para guardarlo en JSON."""
            return {
                "mensaje": str(self.message),
                "categoria": self.category.__name__,
                "fichero": self.filename,
                "linea": self.lineno,
                "texto": self.formatear(),
            }

    # -------------------------------------------------------------- clase anidada 2
    class Contexto:
        """Contexto de avisos: filtros, modo captura y registro de avisos.

        Contiene la subrutina `registrar()`: apunta el aviso en la lista del
        contexto y lo guarda en `ConsTructorBKPRCN/ctrmd`.
        """

        def __init__(self, gestor: "GestorAvisos") -> None:
            self.gestor = gestor
            # Filtros propios de este contexto; None usa los del gestor.
            self._filtros: list[tuple[str, Any, Any, Any, int]] | None = None
            self.registro: list["GestorAvisos.Aviso"] = []  # avisos guardados
            self.capturar = False  # True dentro de catch_warnings(record=True)
            self.ficheros: list[str] = []  # rutas de ctrmd escritas

        def copiar(self) -> "GestorAvisos.Contexto":
            """Devuelve una copia del contexto para un catch_warnings."""
            nuevo = GestorAvisos.Contexto(self.gestor)
            nuevo._filtros = list(self.obtener_filtros())
            nuevo.registro = list(self.registro)
            nuevo.ficheros = list(self.ficheros)
            return nuevo

        def obtener_filtros(self) -> list[tuple[str, Any, Any, Any, int]]:
            """Devuelve los filtros activos (los propios o los del gestor)."""
            if self._filtros is not None:
                return self._filtros
            return self.gestor.filters

        def cambiar_filtros(self, filtros: list[tuple[str, Any, Any, Any, int]]) -> None:
            """Sustituye los filtros de este contexto."""
            self._filtros = filtros

        def registrar(self, aviso: "GestorAvisos.Aviso") -> Path:
            """Subrutina: apunta el aviso y lo guarda en ctrmd.

            Guarda el aviso en `self.registro`, lo escribe como JSON en
            `ConsTructorBKPRCN/ctrmd` y apunta la ruta en `self.ficheros`.
            Devuelve la ruta del fichero creado.
            """
            self.registro.append(aviso)
            ruta = _guardar_en_ctrmd(aviso.como_diccionario())
            self.ficheros.append(str(ruta))
            return ruta

    # -------------------------------------------------------------- funciones unificadas
    def formatear_aviso(
        self,
        message: Any,
        category: type[Warning],
        filename: str,
        lineno: int,
        line: str | None = None,
    ) -> str:
        """Formatea un aviso igual que `formatwarning` del original."""
        return self.Aviso(message, category, filename, lineno, None, line).formatear()

    def mostrar_aviso(self, aviso: "GestorAvisos.Aviso") -> None:
        """Muestra el aviso por pantalla (stderr si no esta capturando)."""
        if self._contexto.capturar:
            return  # en modo captura solo se guarda en el contexto
        destino = aviso.file if aviso.file is not None else sys.stderr
        if destino is None:
            return  # sin salida (pythonw): el aviso se pierde
        try:
            destino.write(aviso.formatear())
        except OSError:
            pass

    def simplefilter(
        self,
        action: str,
        category: type[Warning] = Warning,
        lineno: int = 0,
        append: bool = False,
    ) -> None:
        """Añade un filtro simple: (accion, categoria, linea)."""
        self.filterwarnings(action, "", category, "", lineno, append)

    def filterwarnings(
        self,
        action: str,
        message: str = "",
        category: type[Warning] = Warning,
        module: str = "",
        lineno: int = 0,
        append: bool = False,
    ) -> None:
        """Añade un filtro compilado a la lista de filtros activos."""
        with self._lock:
            filtro = (
                action,
                re.compile(message, re.IGNORECASE) if message else None,
                category if issubclass(category, Warning) else None,
                re.compile(module, re.IGNORECASE) if module else None,
                lineno,
            )
            if append:
                self.filters.append(filtro)
            else:
                self.filters.insert(0, filtro)
            self._filters_version += 1

    def buscar_filtro(
        self,
        categoria: type[Warning],
        texto: str,
        modulo: str,
        lineno: int,
    ) -> str:
        """Devuelve la accion del primer filtro que coincide, o la por defecto."""
        for accion, mensaje_re, cat_filtro, modulo_re, linea_filtro in self._contexto.obtener_filtros():
            if cat_filtro is not None and not issubclass(categoria, cat_filtro):
                continue
            if mensaje_re is not None and not mensaje_re.match(texto):
                continue
            if modulo_re is not None and not modulo_re.match(modulo):
                continue
            if linea_filtro and lineno != linea_filtro:
                continue
            return accion
        return self.defaultaction

    def avisar(
        self,
        message: Any,
        category: type[Warning] = UserWarning,
        stacklevel: int = 2,
        filename: str | None = None,
        lineno: int | None = None,
    ) -> "GestorAvisos.Aviso | None":
        """Emite un aviso: aplica filtros, muestra/captura y guarda en ctrmd.

        - Accion "ignore": no hace nada y devuelve None.
        - Accion "error": lanza la categoria con el mensaje.
        - Otras acciones ("default", "always", "once", "module", "all"):
          crea el Aviso, lo muestra (si no se esta capturando) y lo registra
          en el contexto activo (que lo guarda en ctrmd).
        """
        texto = str(message)
        if filename is None or lineno is None:
            # Busca el fichero y linea de quien llamo a avisar().
            try:
                profundidad = max(1, int(stacklevel) - 1)  # 1 = quien llamo a avisar()
                marco = sys._getframe(profundidad)
                filename = filename or marco.f_code.co_filename
                lineno = lineno or marco.f_lineno
            except (ValueError, AttributeError):
                filename = filename or __file__
                lineno = lineno or 0
        modulo = Path(str(filename)).stem
        linea = int(lineno) if lineno is not None else 0
        accion = self.buscar_filtro(category, texto, modulo, linea)
        if accion == "ignore":
            return None
        if accion == "error":
            raise category(texto)
        aviso = self.Aviso(message, category, str(filename), linea)
        if accion == "once":
            clave = (texto, category.__name__, modulo, linea)
            if clave in self.onceregistry:
                return None
            self.onceregistry[clave] = aviso
        self.mostrar_aviso(aviso)
        self._contexto.registrar(aviso)
        return aviso

    @contextlib.contextmanager
    def catch_warnings(self, record: bool = False) -> Iterator[Any]:
        """Ventana temporal: cambia de contexto y restaura el anterior al salir.

        Si `record` es True devuelve la lista donde se guardan los avisos
        capturados; si es False devuelve None.
        """
        anterior = self._contexto
        nuevo = anterior.copiar()
        nuevo.registro = []
        nuevo.ficheros = []
        nuevo.capturar = record
        self._contexto = nuevo
        try:
            yield nuevo.registro if record else None
        finally:
            self._contexto = anterior


# ================================================================== terminal
def _panel_info() -> dict[str, Any]:
    """Devuelve el panel de informacion y el bloque con su hash."""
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
        "bloque": bloque.como_diccionario(),
        "valida": cadena.es_valida(),
    }


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: info, avisar y filtros."""
    parser = argparse.ArgumentParser(
        prog="BLK1STM2",
        description="Gestor de avisos del sistema STM (ctrmd y neurona principal).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="muestra el panel y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")

    p = sub.add_parser("avisar", help="emite un aviso y lo guarda en ctrmd")
    p.add_argument("--mensaje", default="aviso de prueba")
    p.add_argument("--accion", default="default",
                   choices=["default", "error", "ignore", "always", "all", "module", "once"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="avisar")

    p = sub.add_parser("filtros", help="muestra los filtros activos")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="filtros")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada del modulo."""
    argumentos = sys.argv[1:] if argv is None else argv
    if not argumentos:
        # Sin orden: panel de informacion con el bloque y su hash.
        datos = _panel_info()
        print(datos["panel"])
        return 0 if datos["valida"] else 1
    args = construir_parser().parse_args(argumentos)
    if args.orden == "info":
        datos = _panel_info()
        print(json.dumps(datos, indent=2, ensure_ascii=False) if args.json else datos["panel"])
        return 0 if datos["valida"] else 1
    if args.orden == "filtros":
        gestor = GestorAvisos()
        salida = {
            "defaultaction": gestor.defaultaction,
            "filtros": len(gestor.filters),
            "version": gestor._filters_version,
        }
        print(json.dumps(salida, indent=2, ensure_ascii=False) if args.json else salida)
        return 0
    # Orden `avisar`: aplica el filtro, emite el aviso y lo guarda en ctrmd.
    gestor = GestorAvisos()
    gestor.simplefilter(args.accion, UserWarning)
    try:
        aviso = gestor.avisar(args.mensaje, UserWarning)
        resultado = {
            "emitido": aviso is not None,
            "aviso": aviso.como_diccionario() if aviso is not None else None,
            "ficheros_ctrmd": gestor._contexto.ficheros,
        }
        codigo = 0
    except UserWarning as error:
        resultado = {"emitido": False, "error": str(error)}
        codigo = 1
    if args.json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
    else:
        print(crear_panel([f"{k}: {v}" for k, v in resultado.items()]))
    return codigo


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())