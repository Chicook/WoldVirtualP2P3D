"""
BLK4STM2 - Estado del servidor blockchain del sistema STM.

Que hace:
  - Comprueba si el puerto TCP del servidor blockchain esta abierto.
  - Consulta el endpoint HTTP /status del servidor oficial.
  - Valida el archivo ledger en disco (existencia, JSON y total de bloques).
  - Devuelve un informe completo con el estado del servidor.

Este modulo queda completo y listo para importar, pero no se importa en
ningun otro archivo del proyecto.

Uso en terminal:
    python stm2/BLK4STM2.py
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import json  # lee el ledger y las respuestas HTTP
import socket  # comprueba si el puerto TCP esta abierto
import urllib.request  # consulta el endpoint HTTP /status
from pathlib import Path  # rutas del ledger y del script del servidor
from typing import Any, Dict, Tuple  # tipos genericos

# ------------------------------------------------------------------ constantes
# Puerto por defecto del servidor blockchain.
PUERTO_BLOCKCHAIN_DEFECTO: int = 8545

# Raiz del proyecto y codigo TLLDCD/src (layout E:/CelebroLC o anterior).
_STMPY_DIR = Path(__file__).resolve().parent.parent


def _layout() -> tuple[Path, Path]:
    """Devuelve (sistema, tlldcd_src) segun la ubicacion real del proyecto."""
    padre = _STMPY_DIR.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        return padre, _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"
    return padre.parent, padre.parent / "TLLDCD" / "src"


_CONTRUCCION, _SRC = _layout()

# Archivo ledger oficial en disco.
LEDGER_PATH: Path = _SRC / "STM_CH" / "blockchain_ledger.json"

# Script oficial del servidor blockchain.
BLOCKCHAIN_SCRIPT: Path = _SRC / "STM_BKCH" / "stm_bkch1" / "servidor_oficial.py"

__all__ = [
    "PUERTO_BLOCKCHAIN_DEFECTO",
    "LEDGER_PATH",
    "BLOCKCHAIN_SCRIPT",
    "puerto_abierto",
    "consultar_estado_http",
    "validar_ledger_en_disco",
    "estado_blockchain",
]


def puerto_abierto(host: str = "127.0.0.1", puerto: int = PUERTO_BLOCKCHAIN_DEFECTO, timeout: float = 0.5) -> bool:
    """Comprueba si el socket TCP está abierto y aceptando conexiones."""
    try:
        with socket.create_connection((host, puerto), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def consultar_estado_http(puerto: int = PUERTO_BLOCKCHAIN_DEFECTO, timeout: float = 2.0) -> Tuple[bool, Dict[str, Any]]:
    """Consulta el endpoint /status del servidor oficial de blockchain."""
    url = f"http://127.0.0.1:{puerto}/status"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "WVP-DevManager/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            if res.status == 200:
                datos = json.loads(res.read().decode("utf-8"))
                return True, datos
    except Exception as e:
        return False, {"error": str(e)}
    return False, {"error": "Respuesta no exitosa"}


def validar_ledger_en_disco() -> Tuple[bool, int, str]:
    """Valida la existencia y estructura básica del archivo ledger oficial en disco."""
    if not LEDGER_PATH.is_file():
        return False, 0, f"No existe el archivo ledger en {LEDGER_PATH}"

    try:
        contenido = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        total = contenido.get("total_bloques", len(contenido.get("cadena", [])))
        return True, total, f"Ledger válido con {total} bloques en disco."
    except Exception as e:
        return False, 0, f"Error al leer ledger: {e}"


def estado_blockchain(puerto: int = PUERTO_BLOCKCHAIN_DEFECTO) -> Dict[str, Any]:
    """Devuelve un informe completo del estado del servidor blockchain."""
    abierto = puerto_abierto(puerto=puerto)
    ok_http, info = (False, {})
    if abierto:
        ok_http, info = consultar_estado_http(puerto=puerto)

    ledger_ok, total_bloques, msg_ledger = validar_ledger_en_disco()

    return {
        "puerto": puerto,
        "abierto": abierto,
        "responde_http": ok_http,
        "info_http": info,
        "ledger_ok": ledger_ok,
        "total_bloques_ledger": total_bloques,
        "detalle_ledger": msg_ledger,
        "script_existe": BLOCKCHAIN_SCRIPT.is_file(),
        "ruta_script": str(BLOCKCHAIN_SCRIPT),
    }
