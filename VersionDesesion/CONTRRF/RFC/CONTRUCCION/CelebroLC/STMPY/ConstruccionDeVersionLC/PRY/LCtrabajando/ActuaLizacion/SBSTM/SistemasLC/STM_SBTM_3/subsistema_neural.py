"""
SBSTM.subsistema_neural - Subsistema de Entrenamiento Neural en Runtime y Auto-Refactorizacion
==============================================================================================
Arquitectura WoldVirtualP2P3D 2026.

Responsabilidades centrales:
1. CANAL SOCKET E IMPORTACIONES:
   - Conexion bidireccional con STMGNRL/mainLCSTM.py y clientes externos (Godot, Visor C#)
     mediante sockets TCP (puerto configurable, default 8766) e importaciones directas.
2. VECTORES DE ENTRENAMIENTO Y PESOS NEURONALES EN RUNTIME:
   - Generacion y envio de vectores de entrenamiento hacia la red neuronal principal
     en LC_STM/red_neuronal (capas ENRN, RF_EN, RF_SL, RNP, SLRN - 50 neuronas).
   - Actualizacion Hebbiana, por gradiente y por refuerzo Q-Learning de sinapsis.
   - Creacion de nuevos pesos neuronales en tiempo de ejecucion (.npz y .json).
3. MAQUINA DE COMANDOS Y AUTO-REFACTORIZACION:
   - Conexion con la maquina de comandos de LucIA (RFPRMN / LucIAComandos).
   - Refactorizacion de la infraestructura cognitiva (Python / C#) y del metaverso (GDScript Godot).
   - Particion de archivos grandes (> 450 lineas) y diagnostico AST.
4. DESTINO UNIFICADO DE TRABAJO:
   - Todo artefacto generado para auto-refactorizarse se escribe estrictamente en:
     VersionDesesion/CONTRRF/RFC/CONTRUCCION/LCtrabajando
"""
from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import re
import socket
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Final, List, Optional, Tuple, Union

import numpy as np

# ─── JERARQUIA DE DIRECTORIOS ────────────────────────────────────────────────
CURRENT_FILE: Final[Path] = Path(__file__).resolve()
SBSTM_DIR: Final[Path] = CURRENT_FILE.parent.parent
SRC_DIR: Final[Path] = SBSTM_DIR.parent
TLLDCD_DIR: Final[Path] = SRC_DIR.parent
CONTRRF_DIR: Final[Path] = TLLDCD_DIR.parent
ROOT_DIR: Final[Path] = CONTRRF_DIR.parent

# Directorio obligatorio donde LucIA deposita todo lo que genera para auto-refactorizarse:
LCTRABAJANDO_DIR: Final[Path] = ROOT_DIR / "LCtrabajando"
if not LCTRABAJANDO_DIR.is_dir():
    try:
        LCTRABAJANDO_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

# Directorios de los subsistemas satelite:
LC_STM_DIR: Final[Path] = SRC_DIR / "LC_STM"
RED_NEURONAL_DIR: Final[Path] = LC_STM_DIR / "red_neuronal"
STMGNRL_DIR: Final[Path] = SRC_DIR / "STMGNRL"
MTBGT_DIR: Final[Path] = SRC_DIR / "MTBGT"
VSC_DIR: Final[Path] = SRC_DIR / "VSC#"
STM_CH_DIR: Final[Path] = SRC_DIR / "STM_CH"
PSNRL_DIR: Final[Path] = STM_CH_DIR / "PSNRL"
if not PSNRL_DIR.is_dir():
    try:
        PSNRL_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

for _p in (SRC_DIR, STMGNRL_DIR, SBSTM_DIR, CONTRRF_DIR, ROOT_DIR):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.SBSTM.SubsistemaNeural")


# ═════════════════════════════════════════════════════════════════════════════
# 1. CANAL SOCKET: COMUNICACION IPC CON mainLCSTM.py Y CLIENTES EXTERNOS
# ═════════════════════════════════════════════════════════════════════════════
class CanalSocketLucIA:
    """Canal de comunicacion TCP por sockets para SBSTM.

    Permite a mainLCSTM.py, visores C# o escenas de Godot interactuar con
    el subsistema neural y la maquina de auto-refactorizacion mediante
    tramas JSON delimitadas por salto de linea.
    """

    DEFAULT_HOST: Final[str] = "127.0.0.1"
    DEFAULT_PORT: Final[int] = 8766

    def __init__(
        self,
        manejador_comandos: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
        host: str = DEFAULT_HOST,
        puerto: int = DEFAULT_PORT,
    ) -> None:
        self.host = host
        self.puerto = puerto
        self.manejador_comandos = manejador_comandos
        self._servidor_socket: Optional[socket.socket] = None
        self._hilo_servidor: Optional[threading.Thread] = None
        self._activo = threading.Event()
        self._clientes_conectados = 0
        self._lock = threading.Lock()

    @property
    def activo(self) -> bool:
        return self._activo.is_set()

    def iniciar(self) -> Dict[str, Any]:
        """Arranca el servidor de sockets en un hilo daemon en segundo plano."""
        with self._lock:
            if self.activo:
                return {"ok": True, "arrancado": False, "motivo": "ya estaba activo", "puerto": self.puerto}

            intentos = [self.puerto, self.puerto + 1, self.puerto + 10, 0]
            sock = None
            puerto_final = self.puerto

            for p in intentos:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    sock.bind((self.host, p))
                    sock.listen(5)
                    puerto_final = sock.getsockname()[1]
                    break
                except OSError as e:
                    if sock:
                        sock.close()
                    sock = None
                    continue

            if sock is None:
                return {"ok": False, "motivo": "No se pudo enlazar socket en ningun puerto"}

            self.puerto = puerto_final
            self._servidor_socket = sock
            self._activo.set()
            self._hilo_servidor = threading.Thread(
                target=self._bucle_aceptacion,
                name="CanalSocketLucIA-Listener",
                daemon=True,
            )
            self._hilo_servidor.start()
            logger.info("[CanalSocketLucIA] Servidor escuchando en %s:%d", self.host, self.puerto)
            return {"ok": True, "arrancado": True, "host": self.host, "puerto": self.puerto}

    def _bucle_aceptacion(self) -> None:
        """Acepta conexiones entrantes y las delega a hilos de atencion."""
        if not self._servidor_socket:
            return
        self._servidor_socket.settimeout(1.0)
        while self._activo.is_set():
            try:
                cliente_sock, dir_cliente = self._servidor_socket.accept()
                with self._lock:
                    self._clientes_conectados += 1
                t = threading.Thread(
                    target=self._atender_cliente,
                    args=(cliente_sock, dir_cliente),
                    name=f"CanalSocket-Client-{dir_cliente}",
                    daemon=True,
                )
                t.start()
            except socket.timeout:
                continue
            except OSError:
                break

    def _atender_cliente(self, sock: socket.socket, dir_cliente: Tuple[str, int]) -> None:
        """Procesa peticiones JSON recibidas desde un socket."""
        try:
            lector = sock.makefile("r", encoding="utf-8", errors="replace")
            for linea in lector:
                limpia = linea.strip()
                if not limpia:
                    continue
                try:
                    peticion = json.loads(limpia)
                except Exception as err:
                    respuesta = {"ok": False, "error": f"JSON invalido: {err}"}
                    sock.sendall((json.dumps(respuesta, ensure_ascii=False) + "\n").encode("utf-8"))
                    continue

                if self.manejador_comandos:
                    try:
                        respuesta = self.manejador_comandos(peticion)
                    except Exception as err:
                        respuesta = {"ok": False, "error": f"Fallo al procesar comando: {err}"}
                else:
                    respuesta = {"ok": True, "mensaje": "Comando recibido sin despachador", "eco": peticion}

                sock.sendall((json.dumps(respuesta, ensure_ascii=False) + "\n").encode("utf-8"))
        except Exception as exc:
            logger.debug("[CanalSocketLucIA] Conexion terminada con %s: %s", dir_cliente, exc)
        finally:
            try:
                sock.close()
            except OSError:
                pass
            with self._lock:
                self._clientes_conectados = max(0, self._clientes_conectados - 1)

    def detener(self) -> Dict[str, Any]:
        """Detiene el listener y libera el socket."""
        with self._lock:
            if not self.activo:
                return {"ok": True, "detenido": False}
            self._activo.clear()
            if self._servidor_socket:
                try:
                    self._servidor_socket.close()
                except OSError:
                    pass
                self._servidor_socket = None
            return {"ok": True, "detenido": True}

    @staticmethod
    def enviar_mensaje(
        peticion: Dict[str, Any],
        host: str = DEFAULT_HOST,
        puerto: int = DEFAULT_PORT,
        timeout: float = 10.0,
    ) -> Dict[str, Any]:
        """Metodo de cliente estatico para enviar una peticion y leer la respuesta."""
        try:
            with socket.create_connection((host, puerto), timeout=timeout) as sock:
                trama = json.dumps(peticion, ensure_ascii=False) + "\n"
                sock.sendall(trama.encode("utf-8"))
                lector = sock.makefile("r", encoding="utf-8", errors="replace")
                linea = lector.readline()
                if not linea:
                    return {"ok": False, "error": "El servidor cerro la conexion sin responder"}
                return json.loads(linea.strip())
        except Exception as err:
            return {"ok": False, "error": f"Error de comunicacion socket: {err}"}


# ═════════════════════════════════════════════════════════════════════════════
# 2. ENTRENADOR DE PESOS EN RUNTIME: CONEXION CON LC_STM/red_neuronal
# ═════════════════════════════════════════════════════════════════════════════
class EntrenadorPesosRuntime:
    """Orquesta el envio de vectores de entrenamiento a LC_STM/red_neuronal

    Interconecta las 5 capas neuronales de LucIA:
      - ENRN (10 neuronas de entrada)
      - RF_EN (10 neuronas de refuerzo y Q-Learning)
      - RF_SL (10 neuronas de gradiente y salida por refuerzo)
      - RNP (10 neuronas nucleares de procesamiento)
      - SLRN (10 neuronas de salida y modulacion de voz)
    y el transductor central ConversorRespuestaPesos de compat_local.
    """

    DIM_VECTOR: Final[int] = 50

    def __init__(self) -> None:
        self.pasos_entrenamiento = 0
        self.deriva_acumulada = 0.0
        try:
            snaps = sorted(LCTRABAJANDO_DIR.glob("pesos_runtime_lucia_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
            for sn in snaps[:20]:
                try:
                    if sn.stat().st_size > 10:
                        with open(sn, "r", encoding="utf-8") as _f:
                            _d = json.load(_f)
                        _p = int(_d.get("pasos_entrenamiento", 0))
                        if _p > self.pasos_entrenamiento:
                            self.pasos_entrenamiento = _p
                            self.deriva_acumulada = float(_d.get("deriva_acumulada", 0.0))
                except Exception:
                    continue
        except Exception:
            pass
        self.norma_historica: List[float] = []
        self._conversor_local = None
        self._neuronas_reales: Dict[str, Any] = {}
        self._inicializar_conexiones_red()

    def _inicializar_conexiones_red(self) -> None:
        """Carga el transductor de 50 neuronas y los modulos de LC_STM/red_neuronal."""
        try:
            from STM_BKCH.stm_bkch1.compat_local import get_conversor_pesos
            self._conversor_local = get_conversor_pesos()
            self.deriva_acumulada = float(getattr(self._conversor_local, "deriva_acumulada", 0.0))
        except Exception as err:
            logger.warning("[EntrenadorPesosRuntime] No se pudo cargar conversor local: %s", err)

        # Carga defensiva de clases de neuronas reales
        try:
            from LC_STM.red_neuronal.RF_EN.RFEN1_RN_1 import NeuronaRefuerzoQLearning
            self._neuronas_reales["RF_EN_Q"] = NeuronaRefuerzoQLearning(input_size=10, output_size=5)
        except Exception as e:
            logger.debug("[EntrenadorPesosRuntime] RF_EN_Q no disponible: %s", e)

        try:
            from LC_STM.red_neuronal.RF_SL.RFSL1.RF_SL1_1 import GradientBoostingOptimizer
            self._neuronas_reales["RF_SL_GB"] = GradientBoostingOptimizer()
        except Exception as e:
