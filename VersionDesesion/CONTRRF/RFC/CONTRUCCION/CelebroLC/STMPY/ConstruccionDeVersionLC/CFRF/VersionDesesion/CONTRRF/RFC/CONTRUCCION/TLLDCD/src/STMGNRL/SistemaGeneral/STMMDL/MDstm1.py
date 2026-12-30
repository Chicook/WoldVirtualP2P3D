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
import re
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

    def arrancar_servidor(self) -> Dict[str, Any]:
        """[ES] Inicia el servidor TCP/NDJSON del Hub en segundo plano.
        [EN] Starts the Hub TCP/NDJSON server in the background.
        """
        return self._servidor.arrancar()

    def parar_servidor(self) -> None:
        """[ES] Detiene el servidor TCP/NDJSON del Hub.
        [EN] Stops the Hub TCP/NDJSON server.
        """
        self._servidor.parar()


class Comunidad:
    """[ES] Representa la comunidad de usuarios, avatares y agentes de LucIA en la red P2P.
    [EN] Represents the community of users, avatars, and LucIA agents on the P2P network.

    [ES]
    Extiende el registro básico de miembros con un canal TCP/NDJSON (socket)
    que recibe eventos, pruebas de presencia 3D y propuestas en tiempo real.

    Propuestas integradas desde la carpeta Comunidad/ aplicables al metaverso:
      · ProofOfPresence (C#)       → PresenceClaim / PresenceProof / NonceCache
        Equivalente Python: registrar_prueba_presencia()
      · PresenceLedger (C#)        → Libro mayor de encuentros P2P (en memoria y seguro)
        Equivalente Python: ledger_presencia (dict thread-safe)
      · PresenceArea (C# / GDScript) → Detección física 3D en Godot
        Notifica al orquestador Python vía socket cuando dos avatares se encuentran (<15m).
      · demo.js                    → Portal web interactivo y multilingüe de la DAO 3D.
      · Security Review            → Auditoría Zero-Trust y mitigación de replay attacks.

    Protocolo Socket (NDJSON - 1 línea JSON por mensaje):
      Tipos de mensaje entrante:
        · "registrar_miembro"  → {id, info}
        · "presencia"          → {issuer_id, witness_id, chunk, pos, ts, nonce, sig_issuer, sig_witness}
        · "listar_miembros"    → {} (devuelve la lista de miembros)
        · "listar_propuestas"  → {} (lista archivos de Comunidad/)
        · "leer_propuesta"     → {nombre} (devuelve el contenido de una propuesta)
        · "estado"             → {} (métricas del nodo)

    [EN]
    Extends basic peer/agent registration with a TCP/NDJSON socket channel
    receiving real-time events, 3D presence proofs, and proposals.

    Integrated proposals from Comunidad/ applied to the metaverse:
      · ProofOfPresence (C#)       → PresenceClaim / PresenceProof / NonceCache
        Python equivalent: registrar_prueba_presencia()
      · PresenceLedger (C#)        → P2P encounter ledger (thread-safe in-memory)
        Python equivalent: ledger_presencia
      · PresenceArea (C# / GDScript) → 3D physical encounter detection in Godot
        Notifies Python orchestrator via socket upon avatar proximity (<15m).
      · demo.js                    → Interactive multilingual 3D DAO web portal.
      · Security Review            → Zero-Trust architecture and replay attack defenses.

    Socket Protocol (NDJSON - newline-delimited JSON):
      Incoming message types:
        · "registrar_miembro"  → {id, info}
        · "presencia"          → {issuer_id, witness_id, chunk, pos, ts, nonce, sig_issuer, sig_witness}
        · "listar_miembros"    → {} (returns member list)
        · "listar_propuestas"  → {} (lists files in Comunidad/)
        · "leer_propuesta"     → {nombre} (returns content of a proposal)
        · "estado"             → {} (returns node metrics)
    """

    # [ES] Ruta canónica a la carpeta de propuestas de la comunidad
    # [EN] Canonical path to the community proposals directory
    COMUNIDAD_DIR: Path = (
        Path(__file__).resolve().parents[7]
        / "VersionDesesion"
        / "SistemaPrincipal"
        / "PRY"
        / "Archivo"
        / "Comunidad"
    )

    # [ES] Parámetros del servidor socket de propuestas (puerto 9876, 64 KB max)
    # [EN] Proposal socket server parameters (port 9876, 64 KB max payload)
    HOST_DEFAULT: str = "127.0.0.1"
    PUERTO_DEFAULT: int = 9876
    MAX_PAYLOAD: int = 65_536

    def __init__(
        self,
        host: str = HOST_DEFAULT,
        puerto: int = PUERTO_DEFAULT,
        arrancar_servidor: bool = False,
        presence_verifier: Callable[[dict[str, Any]], bool] | None = None,
        presence_authorizer: Callable[[str, str, str], bool] | None = None,
        presence_audience: str = "wvp-presence",
    ) -> None:
        """[ES] Inicializa el gestor de comunidad, libro mayor de presencia e índice de propuestas.
        [EN] Initializes the community manager, presence ledger, and proposals index.

        [ES] Sin adaptadores de verificación/autorización la admisión de presencia
        falla cerrada (F12): nunca se registran claims sin verificar.
        [EN] Without verification/authorization adapters, presence admission is
        fail-closed (F12): unverified claims are never registered.
        """
        # [ES] Registro de miembros thread-safe / [EN] Thread-safe members registry
        self.miembros: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

        # [ES] Adaptadores Zero-Trust de presencia (F12) / [EN] Zero-Trust presence adapters
        self._presence_verifier = presence_verifier
        self._presence_authorizer = presence_authorizer
        self._presence_audience = presence_audience

        # [ES] Libro mayor de presencia P2P (PresenceLedger) / [EN] Presence ledger
        # Clave / Key: claim_id ("issuer+witness@minuto")
        # Valor / Value: dict PresenceProof
        self.ledger_presencia: Dict[str, Dict[str, Any]] = {}
        self._nonces_vistos: Dict[str, float] = {}  # nonce_key -> timestamp

        # [ES] Servidor socket TCP / [EN] TCP socket server
        self.host = host
        self.puerto = puerto
        self._servidor = _ServidorNDJSON(
            host=self.host,
            puerto=self.puerto,
            despachador=self._despachar_mensaje,
            nombre_hilo="ComunidadSocketSrv",
            max_payload=self.MAX_PAYLOAD,
        )

        # [ES] Índice de propuestas en Comunidad/ / [EN] Proposals index in Comunidad/
        self._propuestas_index: Dict[str, str] = {}
        self._indexar_propuestas()

        if arrancar_servidor:
            self.arrancar_servidor()

    @property
    def _servidor_activo(self) -> bool:
        return self._servidor.activo

    # ------------------------------------------------------------------ #
    # [ES] API básica de miembros / [EN] Basic members API                 #
    # ------------------------------------------------------------------ #

    def registrar_miembro(self, id_miembro: str, info: Dict[str, Any]) -> None:
        """[ES] Registra o actualiza un miembro o agente con su marca de tiempo.
        [EN] Registers or updates a member or agent with its timestamp.
        """
        with self.lock:
            self.miembros[id_miembro] = {**info, "_ts": time.time()}

    def obtener_miembro(self, id_miembro: str) -> Optional[Dict[str, Any]]:
        """[ES] Obtiene la información de un miembro por su identificador.
        [EN] Retrieves member information by peer ID.
        """
        with self.lock:
            return self.miembros.get(id_miembro)

    def listar_miembros(self) -> List[Dict[str, Any]]:
        """[ES] Devuelve la lista completa de miembros registrados.
        [EN] Returns the full list of registered members.
        """
        with self.lock:
            return list(self.miembros.values())

    # ------------------------------------------------------------------ #
    # [ES] Prueba de Presencia Zero-Trust (ProofOfPresence)               #
    # [EN] Zero-Trust Proof of Presence (ProofOfPresence)                 #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _claim_id(issuer: str, witness: str, ts: float) -> str:
        """[ES] Genera la clave única por par de peers por minuto (a+b@minuto).
        [EN] Generates unique key per peer pair per minute (a+b@minute).
        """
        a, b = sorted([issuer, witness])
        return f"{a}+{b}@{int(ts) // 60}"

    @staticmethod
    def _canonical(
        issuer: str,
        witness: str,
        chunk: str,
        x: float,
        y: float,
        z: float,
        ts: float,
        nonce: str,
    ) -> str:
        """[ES] Genera la cadena canónica de serialización compatible con C# ECDSA.
        [EN] Generates canonical serialization string compatible with C# ECDSA.
        """
        return "|".join([
            "WVP1", issuer, witness, chunk,
            f"{x:.2f}", f"{y:.2f}", f"{z:.2f}",
            str(int(ts)), nonce,
        ])

    def _nonce_fresco(self, key: str, nonce: str, ttl_segundos: float = 600.0) -> bool:
        """[ES] Valida que el nonce no se haya usado antes (mitigación de replay attacks).
        [EN] Validates that the nonce has not been seen before (replay attack mitigation).
        """
        ahora = time.time()
        full_key = f"{key}:{nonce}"
        with self.lock:
            expirados = [
                k for k, t in self._nonces_vistos.items()
                if ahora - t > ttl_segundos
            ]
            for k in expirados:
                del self._nonces_vistos[k]
            if full_key in self._nonces_vistos:
                return False
            self._nonces_vistos[full_key] = ahora
        return True

    def configurar_verificacion_presencia(
        self,
        verificador: Callable[[dict[str, Any]], bool],
        autorizador: Callable[[str, str, str], bool],
        audience: str = "wvp-presence",
    ) -> None:
        """[ES] Conecta los adaptadores reales de firma (ECDSA) y autorización.
        [EN] Wires the real signature (ECDSA) and authorization adapters.
        """
        self._presence_verifier = verificador
        self._presence_authorizer = autorizador
        self._presence_audience = audience

    _RE_NONCE = re.compile(r"[0-9a-f]{32,128}")

    def registrar_prueba_presencia(self, prueba: Dict[str, Any]) -> Dict[str, Any]:
        """[ES] Recibe, valida y almacena una prueba PresenceProof transmitida por socket.
        Fail-closed (F12): sin adaptadores de verificación/autorización no se admite
        ningún claim. Con adaptadores, exige frescura (<=60s), caducidad futura,
        audience exacta, nonce hexadecimal de un solo uso, firmas presentes,
        verificación criptográfica del claim completo y autorización de emisor Y
        testigo antes de tocar ledger, nonces o miembros.

        [EN] Receives, validates, and stores a PresenceProof received via socket.
        Fail-closed (F12): without verification/authorization adapters no claim is
        admitted. With adapters, requires freshness (<=60s), future expiry, exact
        audience, single-use hex nonce, present signatures, cryptographic
        verification of the full claim, and authorization of BOTH issuer and
        witness before touching ledger, nonces, or members.
        """
        ahora = time.time()
        if self._presence_verifier is None or self._presence_authorizer is None:
            return {
                "ok": False,
                "motivo": "fail-closed: sin adaptadores de verificacion de presencia / "
                          "no presence verification adapters configured",
            }

        issuer = str(prueba.get("issuer_id", ""))
        witness = str(prueba.get("witness_id", ""))
        chunk = str(prueba.get("chunk", ""))
        nonce = str(prueba.get("nonce", ""))
        pos = prueba.get("pos", {})

        try:
            ts = float(prueba.get("ts", 0.0))
        except (TypeError, ValueError):
            return {"ok": False, "motivo": "timestamp invalido / invalid timestamp"}
        try:
            expires_at = float(prueba.get("expires_at", 0.0))
        except (TypeError, ValueError):
            return {"ok": False, "motivo": "expires_at invalido / invalid expires_at"}

        if abs(ahora - ts) > 60:
            return {"ok": False, "motivo": "timestamp demasiado antiguo / timestamp too old"}
        if expires_at <= ahora:
            return {"ok": False, "motivo": "claim caducado / expired claim"}
        if str(prueba.get("audience", "")) != self._presence_audience:
            return {"ok": False, "motivo": "audience incorrecta / wrong audience"}
        if not issuer or not witness or issuer == witness:
            return {"ok": False, "motivo": "ids de peer invalidos / invalid peer ids"}
        if not self._RE_NONCE.fullmatch(nonce):
            return {"ok": False, "motivo": "nonce invalido / invalid nonce"}
        if not str(prueba.get("sig_issuer", "")) or not str(prueba.get("sig_witness", "")):
            return {"ok": False, "motivo": "firmas ausentes / missing signatures"}

        try:
            firma_valida = bool(self._presence_verifier(prueba))
        except Exception:  # noqa: BLE001 - adaptador externo: cualquier fallo rechaza (fail-closed)
            firma_valida = False
        if not firma_valida:
            return {"ok": False, "motivo": "firma no verificada / signature not verified"}

        for sujeto in (issuer, witness):
            try:
                autorizado = bool(self._presence_authorizer(
                    sujeto, "presencia.registrar", f"chunk:{chunk}"))
            except Exception:  # noqa: BLE001 - adaptador externo: cualquier fallo deniega (fail-closed)
                autorizado = False
            if not autorizado:
                return {
                    "ok": False,
                    "motivo": f"autorizacion denegada para {sujeto} / authorization denied",
                }

        cid = self._claim_id(issuer, witness, ts)
        with self.lock:
            if cid in self.ledger_presencia:
                return {"ok": False, "motivo": "prueba duplicada en este minuto / duplicate proof in this minute"}
        if not self._nonce_fresco(issuer, nonce):
            return {"ok": False, "motivo": "nonce repetido (replay attack) / repeated nonce"}

        with self.lock:
            self.ledger_presencia[cid] = {
                "issuer_id": issuer,
                "witness_id": witness,
                "chunk": chunk,
                "pos": pos,
                "ts": ts,
                "nonce": nonce,
                "sig_issuer": prueba.get("sig_issuer", ""),
                "sig_witness": prueba.get("sig_witness", ""),
                "cid_ipfs": prueba.get("cid_ipfs", ""),
                "lucia_summary": prueba.get("lucia_summary", ""),
                "_recibido": ahora,
            }

        # [ES] Auto-registro de peers como miembros / [EN] Auto-register peers as members
        self.registrar_miembro(issuer, {"tipo": "peer", "ultimo_chunk": chunk})
        self.registrar_miembro(witness, {"tipo": "peer", "ultimo_chunk": chunk})
        return {"ok": True, "cid": cid}

    def encuentros_unicos_semana(self, peer_id: str) -> int:
        """[ES] Cuenta el número de peers distintos con los que se ha encontrado en 7 días.
        [EN] Counts the number of distinct peers met within the past 7 days.
        """
        ahora = time.time()
        semana = 7 * 24 * 3600
        peers: set[str] = set()
        with self.lock:
            for v in self.ledger_presencia.values():
                if ahora - v["ts"] > semana:
                    continue
                if v["issuer_id"] == peer_id:
                    peers.add(v["witness_id"])
                elif v["witness_id"] == peer_id:
                    peers.add(v["issuer_id"])
        return len(peers)

    def han_coincidido(self, a: str, b: str, minutos: int = 60) -> bool:
        """[ES] Comprueba si dos avatares han coincidido en los últimos N minutos.
        [EN] Checks if two avatars met within the last N minutes.
        """
        ahora = time.time()
        with self.lock:
            for v in self.ledger_presencia.values():
                par = {v["issuer_id"], v["witness_id"]}
                if par == {a, b} and ahora - v["ts"] < minutos * 60:
                    return True
        return False

    # ------------------------------------------------------------------ #
    # [ES] Índice de propuestas de Comunidad/                            #
    # [EN] Proposals index from Comunidad/                               #
    # ------------------------------------------------------------------ #

    def _indexar_propuestas(self) -> None:
        """[ES] Escanea la carpeta Comunidad/ y registra los archivos en memoria.
        [EN] Scans Comunidad/ directory and registers files into memory index.
        """
        self._propuestas_index.clear()
        if not self.COMUNIDAD_DIR.is_dir():
            return
        for archivo in sorted(self.COMUNIDAD_DIR.iterdir()):
            if archivo.is_file():
                self._propuestas_index[archivo.name] = str(archivo)

    def listar_propuestas(self) -> List[Dict[str, str]]:
        """[ES] Devuelve la lista de propuestas comunitarias con nombre, ruta y tipo.
        [EN] Returns the list of community proposals with name, path, and type.
        """
        return [
            {"nombre": nombre, "ruta": ruta, "tipo": Path(ruta).suffix}
            for nombre, ruta in self._propuestas_index.items()
        ]

    def leer_propuesta(self, nombre: str) -> Optional[str]:
        """[ES] Lee y devuelve el contenido textual de una propuesta por su nombre.
        [EN] Reads and returns textual content of a proposal by filename.
        """
        ruta = self._propuestas_index.get(nombre)
        if ruta is None:
            return None
        try:
            return Path(ruta).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    # ------------------------------------------------------------------ #
    # [ES] Servidor TCP/NDJSON (Socket de Comunidad y Presencia)          #
    # [EN] TCP/NDJSON Server (Community & Presence Socket)               #
    # ------------------------------------------------------------------ #

    def arrancar_servidor(self) -> Dict[str, Any]:
        """[ES] Inicia el servidor socket en un hilo daemon en segundo plano.
        Escucha en host:puerto (ej. 127.0.0.1:9876) y acepta eventos de Godot, web y peers.

        [EN] Starts socket server on a background daemon thread.
        Listens on host:port (e.g. 127.0.0.1:9876) accepting Godot, web, and peer events.
        """
        return self._servidor.arrancar()

    def _despachar_mensaje(self, msg: Dict[str, Any]) -> Dict[str, Any]:
        """[ES] Enruta y ejecuta la acción según el tipo de mensaje recibido.
        [EN] Routes and executes action according to received message type.
        """
        tipo = str(msg.get("tipo", ""))

        if tipo == "registrar_miembro":
            id_m = str(msg.get("id", ""))
            info = msg.get("info", {})
            if not id_m:
                return {"ok": False, "motivo": "id requerido / id required"}
            self.registrar_miembro(id_m, info if isinstance(info, dict) else {})
            return {"ok": True, "miembros": len(self.miembros)}

        if tipo == "presencia":
            return self.registrar_prueba_presencia(msg)

        if tipo == "listar_miembros":
            return {"ok": True, "miembros": self.listar_miembros()}

        if tipo == "listar_propuestas":
            return {"ok": True, "propuestas": self.listar_propuestas()}

        if tipo == "leer_propuesta":
            nombre = str(msg.get("nombre", ""))
            contenido = self.leer_propuesta(nombre)
            if contenido is None:
                return {"ok": False, "motivo": f"propuesta '{nombre}' no encontrada / proposal not found"}
            return {"ok": True, "nombre": nombre, "contenido": contenido}

        if tipo == "estado":
            return {
                "ok": True,
                "miembros_total": len(self.miembros),
                "pruebas_presencia": len(self.ledger_presencia),
                "propuestas_indexadas": len(self._propuestas_index),
                "servidor_activo": self._servidor_activo,
                "puerto": self.puerto,
            }

        return {"ok": False, "motivo": f"tipo de mensaje desconocido / unknown type: '{tipo}'"}

    def parar_servidor(self) -> None:
        """[ES] Detiene el servidor socket liberando el puerto.
        [EN] Stops the socket server and releases the port.
        """
        self._servidor.parar()
