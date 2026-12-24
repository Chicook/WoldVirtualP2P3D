"""[ES] Módulo de cableado principal (LcStm) y gestión de comunidad P2P (Comunidad).
[EN] Main wiring hub (LcStm) and P2P community management (Comunidad) module.

[ES]
Proporciona:
  - ``LcStm``: Hub central de descubrimiento, verificación de rutas de los 11
    subsistemas canónicos de ``TLLDCD/src`` y servidor/despachador TCP/NDJSON
    en el puerto 9875 para comunicar Python ↔ GDScript (MTBGT) ↔ C# (VSC#).
  - ``Comunidad``: Registro thread-safe de miembros/avatares, libro mayor de
    pruebas de presencia Zero-Trust (``ProofOfPresence`` / ``PresenceLedger``),
    índice de propuestas en ``Comunidad/`` y servidor TCP/NDJSON en el puerto 9876.

Uso básico de importación / Basic import usage:
    from MDstm1 import LcStm, Comunidad

[EN]
Provides:
  - ``LcStm``: Central discovery and path-verification hub for the 11 canonical
    subsystems in ``TLLDCD/src``, plus a TCP/NDJSON server/dispatcher on port 9875
    bridging Python ↔ GDScript (MTBGT) ↔ C# (VSC#).
  - ``Comunidad``: Thread-safe member/avatar registry, Zero-Trust presence proof
    ledger (``ProofOfPresence`` / ``PresenceLedger``), ``Comunidad/`` proposal
    index, and TCP/NDJSON server on port 9876.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

__all__ = ["LcStm", "Comunidad"]


class _ServidorNDJSON:
    """[ES] Servidor TCP/NDJSON reutilizable en hilo daemon para comunicación local.
    [EN] Reusable daemon-thread TCP/NDJSON server for local IPC communication.
    """

    def __init__(
        self,
        host: str,
        puerto: int,
        despachador: Callable[[Dict[str, Any]], Dict[str, Any]],
        nombre_hilo: str = "NDJSONServer",
        max_payload: int = 65_536,
    ) -> None:
        self.host = host
        self.puerto = puerto
        self._despachador = despachador
        self._nombre_hilo = nombre_hilo
        self.max_payload = max_payload
        self.activo: bool = False
        self.hilo: Optional[threading.Thread] = None
        self.socket_srv: Optional[socket.socket] = None

    def arrancar(self) -> Dict[str, Any]:
        """[ES] Inicia el socket TCP en segundo plano y comienza a aceptar conexiones.
        [EN] Starts the background TCP socket and begins accepting connections.
        """
        if self.activo:
            return {
                "ok": True,
                "motivo": "ya estaba activo / already active",
                "puerto": self.puerto,
            }

        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((self.host, self.puerto))
            srv.listen(8)
            srv.settimeout(1.0)
            self.socket_srv = srv
        except OSError as err:
            return {
                "ok": False,
                "motivo": f"no se pudo abrir socket / failed to open socket: {err}",
            }

        self.activo = True
        self.hilo = threading.Thread(
            target=self._bucle_aceptacion,
            daemon=True,
            name=self._nombre_hilo,
        )
        self.hilo.start()
        return {"ok": True, "puerto": self.puerto, "host": self.host}

    def parar(self) -> None:
        """[ES] Detiene el bucle de aceptación y cierra el socket servidor.
        [EN] Stops the accept loop and closes the server socket.
        """
        self.activo = False
        if self.socket_srv is not None:
            try:
                self.socket_srv.close()
            except OSError:
                pass
            self.socket_srv = None

    def _bucle_aceptacion(self) -> None:
        while self.activo and self.socket_srv is not None:
            try:
                conn, addr = self.socket_srv.accept()
            except OSError:
                continue
            threading.Thread(
                target=self._atender_cliente,
                args=(conn, addr),
                daemon=True,
            ).start()

    def _atender_cliente(self, conn: socket.socket, _addr: Any) -> None:
        try:
            conn.settimeout(10.0)
            datos = bytearray()
            excedido = False
            while b"\n" not in datos:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                datos.extend(chunk)
                if len(datos) > self.max_payload:
                    excedido = True
                    break

            if excedido:
                self._responder(
                    conn,
                    {
                        "ok": False,
                        "motivo": f"payload excede MAX_PAYLOAD ({self.max_payload} bytes) / payload exceeds MAX_PAYLOAD",
                    },
                )
                return

            linea = datos.split(b"\n")[0].strip()
            if len(linea) > self.max_payload:
                self._responder(
                    conn,
                    {
                        "ok": False,
                        "motivo": f"payload excede MAX_PAYLOAD ({self.max_payload} bytes) / payload exceeds MAX_PAYLOAD",
                    },
                )
                return
            if not linea:
                return

            try:
                msg = json.loads(linea.decode("utf-8", errors="replace"))
            except (ValueError, UnicodeDecodeError):
                self._responder(conn, {"ok": False, "motivo": "JSON invalido / invalid JSON"})
                return

            if not isinstance(msg, dict):
                self._responder(conn, {"ok": False, "motivo": "el payload debe ser un objeto JSON / payload must be a JSON object"})
                return

            self._responder(conn, self._despachador(msg))
        except (OSError, socket.timeout):
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    @staticmethod
    def _responder(conn: socket.socket, payload: Dict[str, Any]) -> None:
        try:
            conn.sendall((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        except OSError:
            pass


class LcStm:
    """[ES] Cableado principal (Hub) de todos los subsistemas Python de TLLDCD/src
    y puente de comunicación por sockets TCP/NDJSON hacia GDScript (MTBGT) y C# (VSC#).
    [EN] Main wiring hub for all Python subsystems in TLLDCD/src and TCP/NDJSON
    socket bridge toward GDScript (MTBGT) and C# (VSC#).

    [ES]
    Centraliza el descubrimiento, verificación de rutas y estado operativo de los
    11 subsistemas canónicos del taller, exponiendo un punto único de consulta y
    despacho de mensajes para el motor Godot 4.7.2 y el Visor 3D en C#.

    Protocolo Socket Hub (NDJSON - 1 línea JSON por mensaje, puerto 9875):
      Tipos de mensaje entrante ("accion"):
        · "estado_cableado" → {} (devuelve puertos y estado de los 11 subsistemas)
        · "ping"            → {origen} (confirma conectividad Python ↔ GDScript/C#)

    [EN]
    Centralizes discovery, path verification, and operational status for all 11
    canonical workshop subsystems, exposing a single query and dispatch endpoint
    for the Godot 4.7.2 engine and the C# 3D Viewer.

    Hub Socket Protocol (NDJSON - newline-delimited JSON, port 9875):
      Incoming message types ("accion"):
        · "estado_cableado" → {} (returns ports and status of all 11 subsystems)
        · "ping"            → {origen} (confirms Python ↔ GDScript/C# connectivity)
    """

    # [ES] Dirección y puerto por defecto del Hub principal (TCP/NDJSON)
    # [EN] Default host and port for the main Hub (TCP/NDJSON)
    HOST_SOCKET: str = "127.0.0.1"
    PUERTO_SOCKET: int = 9875

    # [ES] Lista canónica de carpetas de subsistemas dentro de TLLDCD/src
    # [EN] Canonical list of subsystem directories inside TLLDCD/src
    SUBSISTEMAS_CANONICOS: Tuple[str, ...] = (
        "LC_STM", "SBSTM", "STM_BKCH", "STM_CH", "STM_HRTS",
        "STM_IA", "STM_JSON", "STM_SGR", "STMIPFS", "MTBGT", "VSC#",
    )

    def __init__(self, host: str = HOST_SOCKET, puerto: int = PUERTO_SOCKET) -> None:
        """[ES] Inicializa el Hub de cableado sin arrancar el servidor socket automáticamente.
        [EN] Initializes the wiring hub without starting the socket server automatically.
        """
        self.host: str = host
        self.puerto: int = puerto
        self.src_root: Path = Path(__file__).resolve().parents[2]
        self.subsistemas: Dict[str, Dict[str, Any]] = {}
        self.comunidad: Optional[Comunidad] = None
        self._servidor: _ServidorNDJSON = _ServidorNDJSON(
            host=self.host,
            puerto=self.puerto,
            despachador=self.despachar_socket,
            nombre_hilo="LcStmHubSocketSrv",
        )

    def conectar_subsistemas(self) -> Dict[str, Dict[str, Any]]:
        """[ES] Verifica y registra el estado de cada subsistema dentro de TLLDCD/src.
        [EN] Verifies and registers the status of each subsystem inside TLLDCD/src.
        """
        for nombre in self.SUBSISTEMAS_CANONICOS:
            ruta = self.src_root / nombre
            self.subsistemas[nombre] = {
                "activo": ruta.is_dir(),
                "ruta": str(ruta),
            }
        return self.subsistemas

    def conectar_comunidad(
        self,
        host: str = "127.0.0.1",
        puerto: int = 9876,
        arrancar_servidor: bool = False,
    ) -> "Comunidad":
        """[ES] Crea o devuelve la instancia de ``Comunidad`` asociada al Hub.
        [EN] Creates or returns the ``Comunidad`` instance attached to the Hub.
        """
        if self.comunidad is None:
            self.comunidad = Comunidad(
                host=host,
                puerto=puerto,
                arrancar_servidor=arrancar_servidor,
            )
        elif arrancar_servidor:
            self.comunidad.arrancar_servidor()
        return self.comunidad

    def estado_cableado(self) -> Dict[str, Any]:
        """[ES] Devuelve el mapa unificado del cableado Python ↔ GDScript ↔ C#.
        [EN] Returns the unified Python ↔ GDScript ↔ C# wiring map.
        """
        if not self.subsistemas:
            self.conectar_subsistemas()
        puerto_comunidad = (
            self.comunidad.puerto
            if self.comunidad is not None
            else Comunidad.PUERTO_DEFAULT
        )
        return {
            "host": self.host,
            "puerto_hub": self.puerto,
            "puerto_comunidad": puerto_comunidad,
            "puerto_blockchain": 8545,
            "hub_activo": self._servidor.activo,
            "subsistemas": self.subsistemas,
        }

    def despachar_socket(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """[ES] Enruta mensajes NDJSON recibidos desde GDScript o C#.
        [EN] Routes NDJSON messages received from GDScript or C#.
        """
        accion = str(payload.get("accion", "")).strip()
        if accion == "estado_cableado":
            return {"ok": True, "datos": self.estado_cableado()}
        if accion == "ping":
            return {
                "ok": True,
                "pong": True,
                "origen": payload.get("origen", "desconocido"),
            }
        return {"ok": False, "error": f"Acción desconocida: {accion}"}
