"""
BLK3STM2 - Gestor de entrada y salida (E/S) de archivos del sistema STM.

Que hace:
  - Unifica las operaciones de archivos y carpetas en una clase principal:
    `GestorIO` (leer, escribir, anexar, copiar, mover, eliminar, listar,
    crear carpeta, comprobar existencia y tamaño).
  - Cada operacion que crea o cambia algo registra un JSON en
    `ConsTructorBKPRCN/ctrmd` y devuelve la ruta de ese registro.
  - Al cerrar la sesion (atexit) se entrena primero la neurona principal
    (`BKLC.NeuronaPrincipal`) y despues se vacia `ctrmd`.
  - Incluye el bloque blockchain local (SHA-256), el panel de informacion
    y la linea de ordenes (`info`, `leer`, `escribir`, `listar`, `copiar`,
    `mover`, `eliminar`).

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import functools  # conserva nombre y documentacion de los metodos decorados
import hashlib  # calcula el SHA-256 de cada bloque
import json  # imprime y guarda datos en JSON
import os  # operaciones del sistema de archivos
import shutil  # copia y mueve archivos y carpetas
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo de bloques y registros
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
    setattr(_sys, "_chpy_registrado", True)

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
        setattr(_sys, "_ctrmd_registrado", True)
    numero = len(list(_CTRMD.glob("io_*.json")))
    ruta = _CTRMD / f"io_{numero:04d}.json"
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
            Bloque(0, {"tipo": "genesis", "modulo": "BLK3STM2"}, HASH_GENESIS)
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
    "BLK3STM2 - GESTOR DE ENTRADA Y SALIDA DE ARCHIVOS DEL SISTEMA STM",
    "",
    "QUE HACE:",
    "  Unifica en una clase (GestorIO) las operaciones de archivos y carpetas:",
    "  leer, escribir, anexar, copiar, mover, eliminar, listar, crear carpeta,",
    "  comprobar existencia y tamaño. Cada operacion deja un registro JSON en",
    "  ConsTructorBKPRCN/ctrmd y devuelve su ruta.",
    "",
    "ESTRUCTURA:",
    "  - GestorIO: clase principal.",
    "  - Decorador anidado: auditado (escribe el resultado en ctrmd).",
    "  - Funciones anidadas (metodos): leer, escribir, anexar, copiar, mover,",
    "    eliminar, listar, crear_carpeta, existe, tamaño.",
    "",
    "COMO SE USA:",
    "  importar: from stm2.BLK3STM2 import GestorIO",
    "  en codigo: GestorIO().escribir('nota.txt', 'hola')",
    "  info:     python stm2/BLK3STM2.py info",
    "  leer:     python stm2/BLK3STM2.py leer --ruta nota.txt",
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
            "modulo": "BLK3STM2",
            "descripcion": "Gestor de entrada y salida de archivos con registros en ctrmd.",
            "uso": "GestorIO().leer / escribir / copiar / mover / eliminar / listar",
        }
    )
    return cadena


DESCRIPCION_ES = (
    "BLK3STM2 unifica las operaciones de entrada y salida de archivos en la "
    "clase GestorIO. Sus metodos leer, escribir, anexar, copiar, mover, "
    "eliminar, listar, crear_carpeta, existe y tamaño devuelven un resumen "
    "con la ruta del registro guardado en ConsTructorBKPRCN/ctrmd. El "
    "decorador anidado auditado escribe ese registro sin romper la operacion. "
    "Al cerrar la sesion se entrena NeuronaPrincipal y se vacia ctrmd. "
    "Incluye bloque blockchain SHA-256, panel de informacion y terminal."
)
DESCRIPCION_EN = (
    "BLK3STM2 unifies file input and output operations in the GestorIO class. "
    "Its methods leer, escribir, anexar, copiar, mover, eliminar, listar, "
    "crear_carpeta, existe and tamaño return a summary with the path of the "
    "record saved in ConsTructorBKPRCN/ctrmd. The nested auditado decorator "
    "writes that record without breaking the operation. At session close, "
    "NeuronaPrincipal is trained and ctrmd is emptied. Includes SHA-256 "
    "blockchain block, information panel and terminal."
)


# ================================================================== clase principal
class GestorIO:
    """Clase principal: operaciones unificadas de archivos y carpetas.

    Cada metodo devuelve un diccionario con el resultado y la ruta del
    registro creado en `ConsTructorBKPRCN/ctrmd` (campo `ctrmd`).
    """

    def __init__(self, base: Path | str | None = None) -> None:
        self.base = Path(base) if base is not None else Path.cwd()

    def _ruta(self, ruta: Path | str) -> Path:
        """Convierte `ruta` en Path; si es relativa, la une a `self.base`."""
        camino = Path(ruta)
        if not camino.is_absolute():
            camino = self.base / camino
        return camino

    def auditado(func: Callable[..., Any]) -> Callable[..., Any]:  # type: ignore[misc]
        """Decorador: escribe en ctrmd el resultado de `func`."""

        @functools.wraps(func)
        def envoltura(self: "GestorIO", *args: Any, **kwargs: Any) -> Any:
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

    # -------------------------------------------------------------- funciones unificadas
    @auditado
    def leer(self, ruta: Path | str, codificacion: str = "utf-8") -> dict[str, Any]:
        """Lee un archivo de texto y devuelve su contenido."""
        camino = self._ruta(ruta)
        contenido = camino.read_text(encoding=codificacion)
        return {
            "ruta": str(camino),
            "bytes": camino.stat().st_size,
            "contenido": contenido,
        }

    @auditado
    def leer_bytes(self, ruta: Path | str) -> dict[str, Any]:
        """Lee un archivo en modo binario."""
        camino = self._ruta(ruta)
        datos = camino.read_bytes()
        return {"ruta": str(camino), "bytes": len(datos), "datos": datos}

    @auditado
    def escribir(
        self,
        ruta: Path | str,
        contenido: str,
        modo: str = "w",
        codificacion: str = "utf-8",
    ) -> dict[str, Any]:
        """Escribe texto en un archivo (`w` sobrescribe, `a` anexa)."""
        camino = self._ruta(ruta)
        camino.parent.mkdir(parents=True, exist_ok=True)
        with camino.open(modo, encoding=codificacion) as archivo:
            archivo.write(contenido)
        return {"ruta": str(camino), "modo": modo, "caracteres": len(contenido)}

    @auditado
    def anexar(self, ruta: Path | str, contenido: str, codificacion: str = "utf-8") -> dict[str, Any]:
        """Anexa texto al final de un archivo."""
        return self.escribir(ruta, contenido, "a", codificacion)

    @auditado
    def escribir_bytes(self, ruta: Path | str, datos: bytes) -> dict[str, Any]:
        """Escribe bytes en un archivo."""
        camino = self._ruta(ruta)
        camino.parent.mkdir(parents=True, exist_ok=True)
        camino.write_bytes(datos)
        return {"ruta": str(camino), "bytes": len(datos)}

    @auditado
    def copiar(
        self,
        origen: Path | str,
        destino: Path | str,
        sobrescribir: bool = False,
    ) -> dict[str, Any]:
        """Copia un archivo o carpeta."""
        src = self._ruta(origen)
        dst = self._ruta(destino)
        if dst.exists() and not sobrescribir:
            raise FileExistsError(f"ya existe: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        return {"origen": str(src), "destino": str(dst), "sobrescrito": sobrescribir}

    @auditado
    def mover(
        self,
        origen: Path | str,
        destino: Path | str,
        sobrescribir: bool = False,
    ) -> dict[str, Any]:
        """Mueve o renombra un archivo o carpeta."""
        src = self._ruta(origen)
        dst = self._ruta(destino)
        if dst.exists() and not sobrescribir:
            raise FileExistsError(f"ya existe: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        shutil.move(str(src), str(dst))
        return {"origen": str(src), "destino": str(dst), "sobrescrito": sobrescribir}

    @auditado
    def eliminar(self, ruta: Path | str) -> dict[str, Any]:
        """Elimina un archivo o carpeta."""
        camino = self._ruta(ruta)
        if camino.is_dir() and not camino.is_symlink():
            shutil.rmtree(camino)
        else:
            camino.unlink(missing_ok=True)
        return {"ruta": str(camino), "eliminado": True}

    @auditado
    def listar(self, carpeta: Path | str = ".") -> dict[str, Any]:
        """Lista el contenido de una carpeta."""
        camino = self._ruta(carpeta)
        entradas = []
        for hijo in sorted(camino.iterdir()):
            entradas.append(
                {
                    "nombre": hijo.name,
                    "tipo": "carpeta" if hijo.is_dir() else "archivo",
                    "bytes": hijo.stat().st_size if hijo.is_file() else 0,
                }
            )
        return {"carpeta": str(camino), "total": len(entradas), "entradas": entradas}

    @auditado
    def crear_carpeta(self, ruta: Path | str) -> dict[str, Any]:
        """Crea una carpeta (y sus padres si faltan)."""
        camino = self._ruta(ruta)
        camino.mkdir(parents=True, exist_ok=True)
        return {"ruta": str(camino), "creada": True}

    @auditado
    def existe(self, ruta: Path | str) -> dict[str, Any]:
        """Comprueba si una ruta existe."""
        camino = self._ruta(ruta)
        return {"ruta": str(camino), "existe": camino.exists()}

    @auditado
    def tamaño(self, ruta: Path | str) -> dict[str, Any]:
        """Devuelve el tamaño en bytes de un archivo."""
        camino = self._ruta(ruta)
        return {"ruta": str(camino), "bytes": camino.stat().st_size}


# Alias unificado con el estilo de nombres del proyecto.
GestorArchivos = GestorIO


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
    """Crea el parser con las ordenes del modulo."""
    parser = argparse.ArgumentParser(
        prog="BLK3STM2",
        description="Gestor de entrada y salida de archivos del sistema STM.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="muestra el panel y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")

    p = sub.add_parser("leer", help="lee un archivo de texto")
    p.add_argument("--ruta", required=True)
    p.add_argument("--codificacion", default="utf-8")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="leer")

    p = sub.add_parser("escribir", help="escribe texto en un archivo")
    p.add_argument("--ruta", required=True)
    p.add_argument("--contenido", default="")
    p.add_argument("--modo", default="w", choices=["w", "a"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="escribir")

    p = sub.add_parser("listar", help="lista una carpeta")
    p.add_argument("--carpeta", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="listar")

    p = sub.add_parser("copiar", help="copia un archivo o carpeta")
    p.add_argument("--origen", required=True)
    p.add_argument("--destino", required=True)
    p.add_argument("--sobrescribir", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="copiar")

    p = sub.add_parser("mover", help="mueve o renombra un archivo o carpeta")
    p.add_argument("--origen", required=True)
    p.add_argument("--destino", required=True)
    p.add_argument("--sobrescribir", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="mover")

    p = sub.add_parser("eliminar", help="elimina un archivo o carpeta")
    p.add_argument("--ruta", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="eliminar")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada del modulo."""
    argumentos = sys.argv[1:] if argv is None else argv
    if not argumentos:
        datos = _panel_info()
        print(datos["panel"])
        return 0 if datos["valida"] else 1
    args = construir_parser().parse_args(argumentos)
    if args.orden == "info":
        datos = _panel_info()
        print(json.dumps(datos, indent=2, ensure_ascii=False) if args.json else datos["panel"])
        return 0 if datos["valida"] else 1

    gestor = GestorIO()
    try:
        if args.orden == "leer":
            resultado = gestor.leer(args.ruta, args.codificacion)
        elif args.orden == "escribir":
            resultado = gestor.escribir(args.ruta, args.contenido, args.modo)
        elif args.orden == "listar":
            resultado = gestor.listar(args.carpeta)
        elif args.orden == "copiar":
            resultado = gestor.copiar(args.origen, args.destino, args.sobrescribir)
        elif args.orden == "mover":
            resultado = gestor.mover(args.origen, args.destino, args.sobrescribir)
        elif args.orden == "eliminar":
            resultado = gestor.eliminar(args.ruta)
        else:
            resultado = {"error": "orden desconocida"}
        codigo = 0
    except (OSError, ValueError, TypeError) as error:
        resultado = {"error": str(error)}
        codigo = 1
    if args.json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False, default=str))
    else:
        print(crear_panel([f"{k}: {v}" for k, v in resultado.items() if k != "entradas"]))
    return codigo


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
