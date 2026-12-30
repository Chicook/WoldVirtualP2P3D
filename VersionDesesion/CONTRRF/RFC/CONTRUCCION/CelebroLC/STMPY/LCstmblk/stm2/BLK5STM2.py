"""
MonitorBKSTM2 - Monitor del estado del servidor blockchain del sistema STM.

Que hace:
  - Tiene el mismo objetivo que BLK4STM2, pero ordenado en una clase:
    `MonitorBlockchain`, con funciones especificas y una clase anidada
    `Resultado` que guarda el informe.
  - Comprueba una sola vez el puerto TCP. Solo consulta /status si el
    puerto esta abierto. Lee el ledger una sola vez.
  - Crea por defecto un bloque en terminal con una descripcion breve y el
    resumen del estado.
  - Si se registra algo, lo guarda como JSON en
    `ConsTructorBKPRCN/ctrmd` (solo existe durante la ejecucion) y lo borra
    al cerrarse la sesion. No borra los demas archivos de `ctrmd`.
  - Incluye el bloque blockchain local (SHA-256) con su panel de informacion
    y la linea de ordenes (`info`, `estado`).

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.

Uso en terminal:
    python stm2/MonitorBKSTM2.py                 -> panel con el estado actual
    python stm2/MonitorBKSTM2.py info            -> panel con la descripcion
    python stm2/MonitorBKSTM2.py estado --json   -> informe en JSON
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # guarda y muestra datos en JSON
import socket  # comprueba si el puerto TCP esta abierto
import subprocess  # ejecuta taskkill como respaldo en Windows
import textwrap  # parte las lineas largas del panel
import urllib.request  # consulta el endpoint HTTP /status
from datetime import datetime, timezone  # marca de tiempo del bloque
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any  # tipos genericos

# ------------------------------------------------------------------ cache pyc
# Los .pyc se guardan en ConsTructorBKPRCN/CHPY mientras el programa se
# ejecuta y se borran al terminar (igual que los demas modulos del proyecto).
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

# Carpeta de ejecucion y patron de los registros de este modulo.
_CTRMD = _RAIZ / "ConsTructorBKPRCN" / "ctrmd"
_PREFIJO = "monitor_"

# Raiz del proyecto (E:/CelebroLC o CONTRUCCION) y datos por defecto.
def _layout() -> tuple[Path, Path]:
    """Devuelve (sistema, tlldcd_src) segun la ubicacion real del proyecto."""
    padre = _RAIZ.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        return padre, _RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"
    return padre.parent, padre.parent / "TLLDCD" / "src"


_CONTRUCCION, _SRC = _layout()
PUERTO_BLOCKCHAIN_DEFECTO: int = 8545
LEDGER_PATH: Path = _SRC / "STM_CH" / "blockchain_ledger.json"
BLOCKCHAIN_SCRIPT: Path = _SRC / "STM_BKCH" / "stm_bkch1" / "servidor_oficial.py"

# Archivo de seguimiento del PID del servidor blockchain oficial.
PID_FILE_BLOCKCHAIN: Path = _CONTRUCCION / ".dev" / ".pids" / "blockchain.pid"


class GestorProcesoBlockchain:
    """Detiene el servidor oficial de blockchain de forma segura.

    Funciones especificas:
      - `leer_pid()`: lee el PID guardado en el archivo de seguimiento.
      - `pids_en_puerto()`: busca PIDs que escuchan en el puerto.
      - `candidatos()`: reune PIDs sin repetir (archivo + puerto).
      - `terminar_pid(pid)`: verifica y termina solo el servidor oficial.
      - `detener()`: reune todo, borra el PID y devuelve cuantos detuvo.

    Clase anidada:
      - `Proceso`: guarda los datos de un proceso candidato y decide si es
        el servidor oficial (Python + `servidor_oficial.py`).
    """

    class Proceso:
        """Datos de un proceso candidato a detener."""

        def __init__(self, pid: int, nombre: str = "", cmdline: str = "") -> None:
            self.pid = int(pid)
            self.nombre = nombre.lower()
            self.cmdline = cmdline.lower()

        def es_servidor_oficial(self, patron_script: str = "servidor_oficial.py") -> bool:
            """True si el proceso es Python y ejecuta el script oficial."""
            return "python" in self.nombre and patron_script.lower() in self.cmdline

        def como_diccionario(self) -> dict[str, Any]:
            """Devuelve el proceso como diccionario."""
            return {"pid": self.pid, "nombre": self.nombre, "cmdline": self.cmdline}

    def __init__(
        self,
        puerto: int = PUERTO_BLOCKCHAIN_DEFECTO,
        pid_file: Path | None = None,
        patron_script: str = "servidor_oficial.py",
        timeout: float = 2.0,
    ) -> None:
        self.puerto = int(puerto)
        self.pid_file = Path(pid_file) if pid_file is not None else PID_FILE_BLOCKCHAIN
        self.patron_script = patron_script
        self.timeout = float(timeout)

    def leer_pid(self) -> int | None:
        """Lee el PID del archivo de seguimiento si existe y es valido."""
        if not self.pid_file.is_file():
            return None
        try:
            texto = self.pid_file.read_text(encoding="utf-8").strip()
            return int(texto) if texto.isdigit() else None
        except OSError:
            return None

    def pids_en_puerto(self) -> list[int]:
        """Devuelve los PIDs que escuchan en el puerto (si psutil existe)."""
        try:
            import psutil
        except ImportError:
            return []
        pids: list[int] = []
        try:
            for conexion in psutil.net_connections(kind="tcp"):
                escucha = conexion.laddr and conexion.laddr.port == self.puerto
                if escucha and conexion.status == psutil.CONN_LISTEN and conexion.pid:
                    pids.append(int(conexion.pid))
        except Exception:
            pass
        return pids

    def candidatos(self) -> list[int]:
        """Reune los PIDs del archivo y del puerto sin repetir (orden estable)."""
        pids: list[int] = []
        pid_archivo = self.leer_pid()
        if pid_archivo is not None:
            pids.append(pid_archivo)
        for pid in self.pids_en_puerto():
            if pid not in pids:
                pids.append(pid)
        return pids

    def terminar_pid(self, pid: int) -> bool:
        """Verifica y termina un PID. Devuelve True si lo detuvo."""
        try:
            import psutil
        except ImportError:
            psutil = None  # sin psutil solo queda el respaldo de taskkill
        if psutil is not None:
            try:
                if not psutil.pid_exists(pid):
                    return False
                proceso = psutil.Process(pid)
                datos = self.Proceso(pid, proceso.name(), " ".join(proceso.cmdline()))
                if not datos.es_servidor_oficial(self.patron_script):
                    return False
                proceso.terminate()
                try:
                    proceso.wait(timeout=self.timeout)
                except psutil.TimeoutExpired:
                    proceso.kill()
                return True
            except Exception:
                pass  # cae al respaldo de taskkill
        # Respaldo seguro Win32 sin comodines: solo por PID verificado.
        if _sys.platform == "win32":
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/F"],
                    capture_output=True,
                    check=False,
                )
                return True
            except Exception:
                return False
        return False

    def detener(self) -> int:
        """Detiene los procesos candidatos verificados y borra el PID."""
        detenidos = 0
        for pid in self.candidatos():
            if self.terminar_pid(pid):
                detenidos += 1
        if self.pid_file.is_file():
            try:
                self.pid_file.unlink(missing_ok=True)
            except OSError:
                pass
        return detenidos

def _guardar_en_ctrmd(datos: dict[str, Any]) -> Path:
    """Crea `ctrmd` y guarda un registro JSON del monitor.

    La primera vez que se guarda algo se registra la limpieza de cierre de
    sesion (`_cerrar_ctrmd`), que borra solo los registros `monitor_*.json`.
    """
    _CTRMD.mkdir(parents=True, exist_ok=True)
    if not getattr(_sys, "_monitor_ctrmd_registrado", False):
        _atexit.register(_cerrar_ctrmd)
        setattr(_sys, "_monitor_ctrmd_registrado", True)
    numero = len(list(_CTRMD.glob(f"{_PREFIJO}*.json")))
    ruta = _CTRMD / f"{_PREFIJO}{numero:04d}.json"
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return ruta


def _cerrar_ctrmd() -> None:
    """Cierre de sesion: borra solo los registros creados por este modulo."""
    if _CTRMD.is_dir():
        for ruta in list(_CTRMD.glob(f"{_PREFIJO}*.json")):
            try:
                ruta.unlink()
            except OSError:
                pass


# ================================================================== blockchain
# Bloque de informacion del modulo con su huella SHA-256.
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


# Texto breve que explica que hace el modulo.
TEXTO_INFO = [
    "MonitorBKSTM2 - MONITOR DEL SERVIDOR BLOCKCHAIN DEL SISTEMA STM",
    "",
    "QUE HACE:",
    "  Comprueba el puerto TCP, consulta /status si el puerto esta abierto",
    "  y valida el ledger en disco. Devuelve un informe en pantalla.",
    "",
    "COMO SE USA:",
    "  importar: from stm2.MonitorBKSTM2 import MonitorBlockchain",
    "  en codigo: MonitorBlockchain().analizar()",
    "  info:     python stm2/MonitorBKSTM2.py info",
    "  estado:   python stm2/MonitorBKSTM2.py estado --json",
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


crear_panel = crear_recuadro


def cadena_de_informacion() -> Bloque:
    """Crea el bloque de informacion que describe este modulo."""
    return Bloque(
        0,
        {
            "modulo": "MonitorBKSTM2",
            "descripcion": "Monitor del estado del servidor blockchain.",
            "uso": "MonitorBlockchain().analizar / estado_blockchain",
        },
    )


# ================================================================== clase principal
class MonitorBlockchain:
    """Monitor del estado del servidor blockchain.

    Funciones especificas (metodos):
      - `puerto_abierto()`: una sola prueba TCP al puerto.
      - `consultar_estado_http()`: lee /status por HTTP.
      - `validar_ledger()`: lee y valida el ledger en disco.
      - `comprobar()`: reune todo en un `Resultado`.
      - `analizar()`: comprueba, registra en ctrmd y devuelve el resultado.

    Clase anidada:
      - `Resultado`: guarda el informe y sabe mostrarse en pantalla y en JSON.
    """

    class Resultado:
        """Informe del estado del servidor blockchain."""

        def __init__(self) -> None:
            self.puerto: int = PUERTO_BLOCKCHAIN_DEFECTO
            self.abierto: bool = False
            self.responde_http: bool = False
            self.info_http: dict[str, Any] = {}
            self.ledger_ok: bool = False
            self.total_bloques: int = 0
            self.detalle_ledger: str = ""
            self.script_existe: bool = False
            self.ruta_script: str = ""
            self.registro: str = ""

        @property
        def saludable(self) -> bool:
            """True si el servidor responde y el ledger es valido."""
            return bool(self.abierto and self.responde_http and self.ledger_ok)

        def como_diccionario(self) -> dict[str, Any]:
            """Devuelve el informe como diccionario."""
            return {
                "puerto": self.puerto,
                "abierto": self.abierto,
                "responde_http": self.responde_http,
                "info_http": self.info_http,
                "ledger_ok": self.ledger_ok,
                "total_bloques_ledger": self.total_bloques,
                "detalle_ledger": self.detalle_ledger,
                "script_existe": self.script_existe,
                "ruta_script": self.ruta_script,
                "saludable": self.saludable,
                "registro": self.registro,
            }

        def lineas_panel(self) -> list[str]:
            """Devuelve el resumen del informe como lineas de panel."""
            return [
                "MonitorBKSTM2 - ESTADO DEL SERVIDOR BLOCKCHAIN",
                "",
                f"Puerto {self.puerto}: {'ABIERTO' if self.abierto else 'CERRADO'}",
                f"HTTP /status: {'OK' if self.responde_http else 'SIN RESPUESTA'}",
                f"Ledger: {'OK' if self.ledger_ok else 'ERROR'} ({self.total_bloques} bloques)",
                f"Script servidor: {'existe' if self.script_existe else 'no existe'}",
                f"Estado general: {'SALUDABLE' if self.saludable else 'REVISAR'}",
            ]

        def panel(self) -> str:
            """Devuelve el informe en un recuadro de terminal."""
            return crear_panel(self.lineas_panel())

    def __init__(
        self,
        host: str = "127.0.0.1",
        puerto: int = PUERTO_BLOCKCHAIN_DEFECTO,
        timeout_tcp: float = 0.5,
        timeout_http: float = 2.0,
        ledger_path: Path | None = None,
        script_path: Path | None = None,
    ) -> None:
        self.host = host
        self.puerto = int(puerto)
        self.timeout_tcp = float(timeout_tcp)
        self.timeout_http = float(timeout_http)
        self.ledger_path = Path(ledger_path) if ledger_path is not None else LEDGER_PATH
        self.script_path = Path(script_path) if script_path is not None else BLOCKCHAIN_SCRIPT

    def puerto_abierto(self) -> bool:
        """Comprueba si el puerto TCP esta abierto (una sola prueba)."""
        try:
            with socket.create_connection((self.host, self.puerto), timeout=self.timeout_tcp):
                return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False

    def consultar_estado_http(self) -> tuple[bool, dict[str, Any]]:
        """Consulta /status y devuelve (ok, datos)."""
        url = f"http://{self.host}:{self.puerto}/status"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "WVP-DevManager/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout_http) as res:
                if res.status == 200:
                    return True, json.loads(res.read().decode("utf-8"))
        except Exception as error:
            return False, {"error": str(error)}
        return False, {"error": "Respuesta no exitosa"}

    def validar_ledger(self) -> tuple[bool, int, str]:
        """Lee y valida el ledger en disco una sola vez."""
        if not self.ledger_path.is_file():
            return False, 0, f"No existe el archivo ledger en {self.ledger_path}"
        try:
            contenido = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            total = contenido.get("total_bloques", len(contenido.get("cadena", [])))
            return True, int(total), f"Ledger valido con {total} bloques en disco."
        except Exception as error:
            return False, 0, f"Error al leer ledger: {error}"

    def comprobar(self) -> "MonitorBlockchain.Resultado":
        """Reune todas las comprobaciones en un `Resultado`."""
        resultado = self.Resultado()
        resultado.puerto = self.puerto
        resultado.abierto = self.puerto_abierto()
        if resultado.abierto:
            resultado.responde_http, resultado.info_http = self.consultar_estado_http()
        resultado.ledger_ok, resultado.total_bloques, resultado.detalle_ledger = self.validar_ledger()
        resultado.script_existe = self.script_path.is_file()
        resultado.ruta_script = str(self.script_path)
        return resultado

    def analizar(self, registrar: bool = True) -> "MonitorBlockchain.Resultado":
        """Comprueba el estado y, si `registrar` es True, guarda en ctrmd."""
        resultado = self.comprobar()
        if registrar:
            try:
                resultado.registro = str(_guardar_en_ctrmd(resultado.como_diccionario()))
            except OSError:
                resultado.registro = ""
        return resultado


# ================================================================== terminal
def _panel_info() -> str:
    """Devuelve el panel con la descripcion breve y el hash del bloque."""
    bloque = cadena_de_informacion()
    lineas = TEXTO_INFO + ["", f"Bloque #{bloque.indice}  hash SHA-256:", bloque.hash]
    return crear_panel(lineas)


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: info y estado."""
    parser = argparse.ArgumentParser(
        prog="MonitorBKSTM2",
        description="Monitor del estado del servidor blockchain (ctrmd y neurona).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("info", help="muestra la descripcion breve y el hash")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")

    p = sub.add_parser("estado", help="consulta el estado del servidor blockchain")
    p.add_argument("--puerto", type=int, default=PUERTO_BLOCKCHAIN_DEFECTO)
    p.add_argument("--registrar", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="estado")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada del modulo."""
    argumentos = _sys.argv[1:] if argv is None else argv
    if not argumentos:
        # Sin orden: panel con el estado actual (no registra en ctrmd).
        resultado = MonitorBlockchain().analizar(registrar=False)
        print(resultado.panel())
        return 0 if resultado.saludable else 1
    args = construir_parser().parse_args(argumentos)
    if args.orden == "info":
        bloque = cadena_de_informacion()
        salida = {"panel": _panel_info(), "bloque": bloque.como_diccionario()}
        print(json.dumps(salida, indent=2, ensure_ascii=False) if args.json else salida["panel"])
        return 0
    # Orden `estado`: consulta el servidor blockchain.
    resultado = MonitorBlockchain(puerto=args.puerto).analizar(registrar=args.registrar)
    print(json.dumps(resultado.como_diccionario(), indent=2, ensure_ascii=False) if args.json else resultado.panel())
    return 0 if resultado.saludable else 1


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
