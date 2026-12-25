"""Módulo de Gestión de Blockchain Local (STM_BKCH) (.dev)
Gestiona el ciclo de vida, estado e integridad del Servidor Oficial de Cuentas
y Blockchain Neuronal (puerto 8545).
"""
from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

from .entorno import configurar_variables_entorno, obtener_python_activo
from .rutas import BLOCKCHAIN_DIR, BLOCKCHAIN_SCRIPT, CONTRUCCION_DIR, DEV_DIR, LEDGER_PATH, PSNRL_DIR


PUERTO_BLOCKCHAIN_DEFECTO: int = 8545
URL_BLOCKCHAIN_DEFECTO: str = f"http://127.0.0.1:{PUERTO_BLOCKCHAIN_DEFECTO}"
PID_FILE_BLOCKCHAIN = DEV_DIR / ".pids" / "blockchain.pid"


# ------------------------------------------------------------------ modulos STM
# El estado del servidor blockchain se importa de CelebroLC/STMPY/stm2:
# BLK4STM2 (estado) y BLK5STM2 (MonitorBlockchain y GestorProcesoBlockchain).
# Se cargan por ruta de archivo para que el editor resuelva los imports
# sin depender de python.analysis.extraPaths.
import importlib.util as _importlib_util

_STMPY_DIR = CONTRUCCION_DIR / "CelebroLC" / "STMPY"


def _cargar_modulo_stm(nombre: str, archivo: str) -> Any:
    """Carga un modulo STM desde su archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / archivo
    clave = f"_stm_{nombre}"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_blk4 = _cargar_modulo_stm("blk4stm2", "BLK4STM2.py")
_blk5 = _cargar_modulo_stm("blk5stm2", "BLK5STM2.py")
consultar_estado_http = _blk4.consultar_estado_http
puerto_abierto = _blk4.puerto_abierto
MonitorBlockchain = _blk5.MonitorBlockchain
GestorProcesoBlockchain = _blk5.GestorProcesoBlockchain


def validar_ledger_en_disco() -> Tuple[bool, int, str]:
    """Valida el ledger oficial en disco con MonitorBlockchain."""
    return MonitorBlockchain(ledger_path=LEDGER_PATH).validar_ledger()


def estado_blockchain(puerto: int = PUERTO_BLOCKCHAIN_DEFECTO) -> Dict[str, Any]:
    """Devuelve el informe del estado del servidor blockchain (MonitorBlockchain)."""
    resultado = MonitorBlockchain(
        puerto=puerto,
        ledger_path=LEDGER_PATH,
        script_path=BLOCKCHAIN_SCRIPT,
    ).comprobar()
    return {
        "puerto": resultado.puerto,
        "abierto": resultado.abierto,
        "responde_http": resultado.responde_http,
        "info_http": resultado.info_http,
        "ledger_ok": resultado.ledger_ok,
        "total_bloques_ledger": resultado.total_bloques,
        "detalle_ledger": resultado.detalle_ledger,
        "script_existe": resultado.script_existe,
        "ruta_script": resultado.ruta_script,
    }



def detener_blockchain() -> int:
    """Detiene el servidor oficial de blockchain con GestorProcesoBlockchain."""
    return GestorProcesoBlockchain(
        puerto=PUERTO_BLOCKCHAIN_DEFECTO,
        pid_file=PID_FILE_BLOCKCHAIN,
        ).detener()





def iniciar_blockchain(
    puerto: int = PUERTO_BLOCKCHAIN_DEFECTO,
    segundo_plano: bool = True,
    sin_cuota_ubicacion: bool = True,
) -> Tuple[bool, str]:
    """Inicia el servidor oficial de blockchain usando el Python canónico de .dev."""
    configurar_variables_entorno()

    if not BLOCKCHAIN_SCRIPT.is_file():
        return False, f"No se encontró el script oficial: {BLOCKCHAIN_SCRIPT}"

    if puerto_abierto(puerto=puerto):
        ok, info = consultar_estado_http(puerto=puerto)
        if ok:
            return True, f"El servidor blockchain ya está activo y respondiendo en el puerto {puerto}."
        return False, f"El puerto {puerto} está ocupado por otro proceso."

    py_exe = obtener_python_activo()

    cmd = [
        str(py_exe),
        str(BLOCKCHAIN_SCRIPT),
        "--puerto",
        str(puerto),
    ]
    if sin_cuota_ubicacion:
        cmd.append("--sin-cuota-ubicacion")

    env = os.environ.copy()

    try:
        if segundo_plano:
            flags = 0
            if sys.platform == "win32":
                flags |= subprocess.CREATE_NO_WINDOW
            proceso = subprocess.Popen(
                cmd,
                cwd=str(BLOCKCHAIN_DIR),
                env=env,
                creationflags=flags,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Registrar PID de forma segura
            try:
                PID_FILE_BLOCKCHAIN.parent.mkdir(parents=True, exist_ok=True)
                PID_FILE_BLOCKCHAIN.write_text(f"{proceso.pid}\n", encoding="utf-8")
            except Exception:
                pass

            # Esperar hasta 4 segundos para comprobar si abrió el puerto
            for _ in range(8):
                time.sleep(0.5)
                if puerto_abierto(puerto=puerto):
                    return True, f"Servidor Blockchain iniciado correctamente (PID {proceso.pid}) en puerto {puerto}."
                if proceso.poll() is not None:
                    return False, f"El proceso terminó prematuramente con código {proceso.returncode}."

            return puerto_abierto(puerto=puerto), f"Proceso lanzado (PID {proceso.pid}), esperando respuesta..."
        else:
            res = subprocess.run(cmd, cwd=str(BLOCKCHAIN_DIR), env=env)
            return res.returncode == 0, f"Proceso finalizado con código {res.returncode}"
    except Exception as e:
        return False, f"Error al iniciar servidor blockchain: {e}"


def reiniciar_blockchain(puerto: int = PUERTO_BLOCKCHAIN_DEFECTO) -> Tuple[bool, str]:
    """Detiene y vuelve a iniciar el servidor blockchain oficial."""
    detener_blockchain()
    time.sleep(1.0)
    return iniciar_blockchain(puerto=puerto, segundo_plano=True)
