"""
BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.

Que hace:
  - Completa la parte de avisos del modulo BLK1STM2: valida y añade filtros
    (filterwarnings / simplefilter), decide que hook muestra o formatea un
    aviso (mostrar_aviso / formatear_aviso) y prepara los patrones de texto
    con cache para no recompilarlos en cada llamada.
  - Todo vive en una clase principal `GestorFiltros` con funciones anidadas
    (metodos) y decoradores anidados:
      * `valida_filtro`: comprueba accion, mensaje, categoria, modulo y linea
        antes de ejecutar (mismos errores que el modulo warnings original).
      * `auditado`: escribe en ConsTructorBKPRCN/ctrmd el resultado de la
        operacion realizada (crea la carpeta solo en tiempo de ejecucion).
      * `en_cache`: guarda en `self._cache` el resultado segun argumentos.
  - Si se crea algo en `ConsTructorBKPRCN/ctrmd`, al cerrar la sesion se
    entrena primero la neurona principal (BKLC.NeuronaPrincipal) y despues
    se vacia la carpeta.
  - Incluye el bloque blockchain local (SHA-256), el panel de informacion y
    la linea de ordenes (`info`, `filtrar`).

Estructura (como se construye):
  1. Utilidades de ejecucion: carpeta `ctrmd`, guardado JSON y cierre.
  2. Blockchain del modulo: `Bloque`, `CadenaBloques`, panel y texto.
  3. Clase principal `GestorFiltros` con decoradores anidados `en_cache`,
     `valida_filtro`, `auditado`; funciones anidadas `compilar`,
     `formatear_aviso`, `mostrar_aviso`, `filterwarnings`, `simplefilter`;
     y clase anidada `Aviso`.
  4. Terminal: `construir_parser`, `main`.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import functools  # conserva nombre y documentacion de los metodos decorados
import hashlib  # calcula el SHA-256 de cada bloque
import json  # imprime y guarda datos en JSON
import re  # compila los patrones de los filtros
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo de bloques y avisos
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any, Callable  # tipos genericos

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
    _sys._chpy_registrado = True

# Carpeta de ejecucion donde se guardan los registros de este modulo.
_CTRMD = _RAIZ / "ConsTructorBKPRCN" / "ctrmd"


def _guardar_en_ctrmd(datos: dict[str, Any]) -> Path:
    """Crea `ConsTructorBKPRCN/ctrmd` y guarda un registro JSON.

    La primera vez que se guarda algo en `ctrmd` se registra la limpieza de
    cierre de sesion (`_cerrar_ctrmd`), que entrena la neurona principal y
    vacia la carpeta.
    """
    _CTRMD.mkdir(parents=True, exist_ok=True)
    if not getattr(_sys, "_ctrmd_registrado", False):
        _atexit.register(_cerrar_ctrmd)
        _sys._ctrmd_registrado = True
    numero = len(list(_CTRMD.glob("registro_*.json")))
    ruta = _CTRMD / f"registro_{numero:04d}.json"
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return ruta


def _cerrar_ctrmd() -> None:
    """Cierre de sesion: entrena la neurona principal y vacia `ctrmd`."""
    try:
        if str(_RAIZ) not in _sys.path:
            _sys.path.insert(0, str(_RAIZ))
        from BKLC import NeuronaPrincipal  # import perezoso para evitar ciclos

        neurona = NeuronaPrincipal()
        neurona.entrenar()
        # Limpieza explicita: los limpiadores registrados dentro de otro
        # atexit pueden no ejecutarse en algunos Python.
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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK2STM2"}, HASH_GENESIS)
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
    "BLK2STM2 - FILTROS, FORMATO Y PRESENTACION DE AVISOS DEL SISTEMA STM",
    "",
    "QUE HACE:",
    "  Valida y añade filtros de avisos (filterwarnings, simplefilter),",
    "  formatea y muestra avisos con hooks sustituibles, y guarda cada",
    "  filtro añadido o aviso mostrado en ConsTructorBKPRCN/ctrmd durante",
    "  la ejecucion. Al cerrar la sesion entrena NeuronaPrincipal y vacia",
    "  ctrmd.",
    "",
    "ESTRUCTURA:",
    "  - GestorFiltros: clase principal.",
    "  - Decoradores anidados: valida_filtro, auditado, en_cache.",
    "  - Funciones anidadas: compilar, formatear_aviso, mostrar_aviso,",
    "    filterwarnings, simplefilter.",
    "  - Clase anidada Aviso: registro de un aviso.",
    "",
    "COMO SE USA:",
    "  importar: from stm2.BLK2STM2 import GestorFiltros",
    "  en codigo: GestorFiltros().simplefilter('ignore')",
    "  info:     python stm2/BLK2STM2.py info",
    "  filtrar:  python stm2/BLK2STM2.py filtrar --accion ignore",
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
            "modulo": "BLK2STM2",
            "descripcion": "Filtros, formato y presentacion de avisos con decoradores y ctrmd.",
            "uso": "GestorFiltros().filterwarnings / simplefilter / mostrar_aviso / formatear_aviso",
        }
    )
    return cadena


# Descripcion amplia del modulo para el INFO_<uuid>.md (ES y EN, misma info).
DESCRIPCION_ES = (
    "BLK2STM2 completa el sistema de avisos del proyecto. Su clase principal "
    "es GestorFiltros. Dentro de la clase hay funciones anidadas que unifican "
    "las funciones del modulo warnings original: compilar() compila y cachea "
    "los patrones de texto de los filtros; formatear_aviso() y mostrar_aviso() "
    "sustituyen a los hooks de formato y presentacion (si el usuario cambia el "
    "hook, se llama al nuevo); filterwarnings() valida y añade un filtro "
    "(accion, mensaje, categoria, modulo, linea y append) y simplefilter() es "
    "el atajo sin mensaje ni modulo. Los decoradores anidados evitan repetir "
    "codigo: en_cache guarda en self._cache el resultado de compilar para no "
    "recompilar; valida_filtro comprueba tipos y acciones antes de ejecutar "
    "(mismos errores que el modulo original); auditado escribe en "
    "ConsTructorBKPRCN/ctrmd el resultado de cada filtro añadido o aviso "
    "mostrado, creando la carpeta solo en tiempo de ejecucion. Al cerrar la "
    "sesion (atexit) se entrena primero la neurona principal de BKLC y despues "
    "se vacia ctrmd. El modulo incluye ademas su bloque blockchain con hash "
    "SHA-256, el panel de informacion y la terminal con las ordenes info y "
    "filtrar, y se puede importar sin ejecutar nada."
)
DESCRIPCION_EN = (
    "BLK2STM2 completes the project warning system. Its main class is "
    "GestorFiltros. Inside the class, nested functions unify the functions of "
    "the original warnings module: compilar() compiles and caches the filter "
    "text patterns; formatear_aviso() and mostrar_aviso() replace the format "
    "and display hooks (if the user changes the hook, the new one is called); "
    "filterwarnings() validates and adds a filter (action, message, category, "
    "module, line and append) and simplefilter() is the shortcut without "
    "message or module. Nested decorators avoid repeated code: en_cache stores "
    "the compile result in self._cache to avoid recompiling; valida_filtro "
    "checks types and actions before running (same errors as the original "
    "module); auditado writes into ConsTructorBKPRCN/ctrmd the result of each "
    "added filter or shown warning, creating the folder only at runtime. At "
    "session close (atexit) the main BKLC neuron is trained first and then "
    "ctrmd is emptied. The module also includes its SHA-256 blockchain block, "
    "the information panel and the terminal with the info and filtrar "
    "commands, and it can be imported without running anything."
)


# ================================================================== clase principal
class GestorFiltros:
    """Clase principal: filtros, formato y presentacion de avisos.

    Unifica en un solo objeto las funciones de filtros y hooks del modulo
    warnings original, con funciones y decoradores anidados:

    Decoradores anidados:
      - `en_cache`: guarda en self._cache el resultado segun los argumentos.
      - `valida_filtro`: valida accion, mensaje, categoria, modulo y linea.
      - `auditado`: escribe el resultado de la funcion en ctrmd.

    Funciones anidadas (metodos):
      - `compilar(texto, banderas)`: compila y cachea una expresion regular.
      - `formatear_aviso(aviso)`: texto del aviso (hook sustituible).
      - `mostrar_aviso(aviso)`: muestra el aviso (hook sustituible).
      - `filterwarnings(...)`: valida y añade un filtro a la lista.
      - `simplefilter(...)`: atajo de filterwarnings sin mensaje ni modulo.
    """

    # Acciones validas para un filtro.
    ACCIONES = ("error", "ignore", "always", "all", "default", "module", "once")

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

        def como_diccionario(self) -> dict[str, Any]:
            """Devuelve el aviso como diccionario para JSON."""
            return {
                "mensaje": str(self.message),
                "categoria": self.category.__name__,
                "fichero": self.filename,
                "linea": self.lineno,
            }

    def __init__(
        self,
        mostrar_hook: Callable[..., Any] | None = None,
        formatear_hook: Callable[..., Any] | None = None,
    ) -> None:
        # Lista de filtros: (accion, regex_mensaje, categoria, regex_modulo, linea)
        self.filtros: list[tuple[str, Any, Any, Any, int]] = []
        self._cache: dict[Any, Any] = {}  # cache de patrones (decorador en_cache)
        self.mostrar_hook = mostrar_hook  # hook externo de mostrar (opcional)
        self.formatear_hook = formatear_hook  # hook externo de formatear (opcional)

    # -------------------------------------------------------------- decoradores anidados
    def en_cache(func: Callable[..., Any]) -> Callable[..., Any]:  # type: ignore[misc]
        """Decorador: guarda en `self._cache` el resultado segun argumentos."""

        @functools.wraps(func)
        def envoltura(self: "GestorFiltros", *args: Any, **kwargs: Any) -> Any:
            clave = (func.__name__, args, tuple(sorted((k, str(v)) for k, v in kwargs.items())))
            if clave not in self._cache:
                self._cache[clave] = func(self, *args, **kwargs)
            return self._cache[clave]

        return envoltura

    def valida_filtro(func: Callable[..., Any]) -> Callable[..., Any]:  # type: ignore[misc]
        """Decorador: valida los datos de un filtro antes de ejecutar `func`.

        Comprueba accion, mensaje, categoria, modulo y linea con los mismos
        errores (ValueError/TypeError) que el modulo warnings original.
        """

        @functools.wraps(func)
        def envoltura(
            self: "GestorFiltros",
            action: str,
            message: str = "",
            category: type[Warning] = Warning,
            module: str = "",
            lineno: int = 0,
            append: bool = False,
        ) -> Any:
            if action not in GestorFiltros.ACCIONES:
                raise ValueError(f"invalid action: {action!r}")
            if not isinstance(message, str):
                raise TypeError("message must be a string")
            if not isinstance(category, type) or not issubclass(category, Warning):
                raise TypeError("category must be a Warning subclass")
            if not isinstance(module, str):
                raise TypeError("module must be a string")
            if not isinstance(lineno, int):
                raise TypeError("lineno must be an int")
            if lineno < 0:
                raise ValueError("lineno must be an int >= 0")
            return func(self, action, message, category, module, lineno, append=append)

        return envoltura

    def auditado(func: Callable[..., Any]) -> Callable[..., Any]:  # type: ignore[misc]
        """Decorador: escribe en ctrmd el resultado de `func`."""

        @functools.wraps(func)
        def envoltura(self: "GestorFiltros", *args: Any, **kwargs: Any) -> Any:
            resultado = func(self, *args, **kwargs)
            try:
                datos = dict(resultado) if isinstance(resultado, dict) else {"resultado": resultado}
                datos["operacion"] = func.__name__
                datos["fecha"] = datetime.now(timezone.utc).isoformat()
                ruta = _guardar_en_ctrmd(datos)
                if isinstance(resultado, dict):
                    resultado = dict(resultado)
                    resultado["ctrmd"] = str(ruta)
            except Exception:
                pass  # el registro en ctrmd no debe romper la operacion
            return resultado

        return envoltura

    # -------------------------------------------------------------- funciones anidadas
    @en_cache
    def compilar(self, texto: str, banderas: int = 0) -> Any:
        """Compila una expresion regular (cacheada por texto y banderas)."""
        return re.compile(texto, banderas)

    def formatear_aviso(self, aviso: "GestorFiltros.Aviso") -> str:
        """Devuelve el texto de un aviso; usa el hook si fue sustituido."""
        if self.formatear_hook is not None and callable(self.formatear_hook):
            return str(self.formatear_hook(
                aviso.message, aviso.category, aviso.filename, aviso.lineno, aviso.line))
        return self._formatear_impl(aviso)

    def _formatear_impl(self, aviso: "GestorFiltros.Aviso") -> str:
        """Formato por defecto: fichero:linea: Categoria: mensaje."""
        texto = f"{aviso.filename}:{aviso.lineno}: {aviso.category.__name__}: {aviso.message}\n"
        if aviso.line:
            texto += f"  {aviso.line.strip()}\n"
        return texto

    @auditado
    def mostrar_aviso(self, aviso: "GestorFiltros.Aviso") -> dict[str, Any]:
        """Muestra un aviso; usa el hook si fue sustituido.

        Devuelve {mostrado, texto, ctrmd} y el decorador `auditado` guarda
        el registro en `ConsTructorBKPRCN/ctrmd`.
        """
        if self.mostrar_hook is not None and callable(self.mostrar_hook):
            self.mostrar_hook(
                aviso.message, aviso.category, aviso.filename, aviso.lineno,
                aviso.file, aviso.line)
            return {"mostrado": True, "texto": self.formatear_aviso(aviso)}
        texto = self._formatear_impl(aviso)
        destino = aviso.file if aviso.file is not None else sys.stderr
        if destino is not None:
            try:
                destino.write(texto)
            except OSError:
                pass  # salida no valida: el aviso se pierde, no rompe
        return {"mostrado": True, "texto": texto, "aviso": aviso.como_diccionario()}

    @auditado
    @valida_filtro
    def filterwarnings(
        self,
        action: str,
        message: str = "",
        category: type[Warning] = Warning,
        module: str = "",
        lineno: int = 0,
        append: bool = False,
    ) -> dict[str, Any]:
        """Valida y añade un filtro de avisos a la lista.

        - `action`: error, ignore, always, all, default, module u once.
        - `message`: expresion regular del mensaje (vacio = cualquiera).
        - `category`: subclase de Warning a la que aplica.
        - `module`: expresion regular del modulo (vacio = cualquiera).
        - `lineno`: linea concreta (0 = cualquiera).
        - `append`: si es True añade al final; si no, al principio.
        Devuelve un resumen del filtro y su registro en ctrmd.
        """
        patron_msg = self.compilar(message, re.IGNORECASE) if message else None
        patron_mod = self.compilar(module) if module else None
        filtro = (action, patron_msg, category, patron_mod, lineno)
        if append:
            self.filtros.append(filtro)
        else:
            self.filtros.insert(0, filtro)
        return {
            "accion": action,
            "categoria": category.__name__,
            "mensaje": message,
            "modulo": module,
            "linea": lineno,
            "append": append,
            "total_filtros": len(self.filtros),
        }

    def simplefilter(
        self,
        action: str,
        category: type[Warning] = Warning,
        lineno: int = 0,
        append: bool = False,
    ) -> dict[str, Any]:
        """Atajo: añade un filtro sin mensaje ni modulo."""
        return self.filterwarnings(action, "", category, "", lineno, append)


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
    """Crea el parser con las ordenes: info y filtrar."""
    parser = argparse.ArgumentParser(
        prog="BLK2STM2",
        description="Filtros y presentacion de avisos del sistema STM (ctrmd y neurona).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="muestra el panel y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")

    p = sub.add_parser("filtrar", help="añade un filtro y lo registra en ctrmd")
    p.add_argument("--accion", default="default",
                   choices=list(GestorFiltros.ACCIONES))
    p.add_argument("--mensaje", default="")
    p.add_argument("--categoria", default="UserWarning")
    p.add_argument("--modulo", default="")
    p.add_argument("--linea", type=int, default=0)
    p.add_argument("--append", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="filtrar")
    return parser


def _resolver_categoria(nombre: str) -> type[Warning]:
    """Convierte el nombre de una categoria en una clase Warning."""
    tabla: dict[str, type[Warning]] = {
        "Warning": Warning,
        "UserWarning": UserWarning,
        "DeprecationWarning": DeprecationWarning,
        "RuntimeWarning": RuntimeWarning,
        "SyntaxWarning": SyntaxWarning,
        "FutureWarning": FutureWarning,
    }
    return tabla.get(nombre, UserWarning)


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
    # Orden `filtrar`: valida el filtro, lo añade y lo guarda en ctrmd.
    gestor = GestorFiltros()
    try:
        resultado = gestor.filterwarnings(
            args.accion, args.mensaje, _resolver_categoria(args.categoria),
            args.modulo, args.linea, args.append)
        codigo = 0
    except (ValueError, TypeError) as error:
        resultado = {"error": str(error)}
        codigo = 1
    if args.json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
    else:
        print(crear_panel([f"{k}: {v}" for k, v in resultado.items()]))
    return codigo


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
