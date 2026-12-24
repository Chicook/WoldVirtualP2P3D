"""
BKSVCB.py - Blockchain Server & Consenso Neuronal de Celebro (Arquitectura 2026)
================================================================================
Servidor de bloques inmutable y libro mayor distribuido para WoldVirtualP2P3D:
  - Transforma blockchain_ledger.json en pesos neuronales nada mas arrancar.
  - Mantiene activa la sincronizacion y actualizacion neuronal durante la sesion.
  - Al cerrar sesion, sube atomicamente el estado y pesos de PSNRL a IPFS.
  - Estructura de bloques criptograficos con hashing doble SHA-256 y Merkle Root.
  - Visualizacion de hashes unicos de cada bloque en terminal en tiempo real.
  - Consenso PoNL (Proof of Neural Learning) y servidor HTTP REST/JSON-RPC.
"""
from __future__ import annotations
import os, sys, time, json, hashlib, logging, re, threading, atexit
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np

logging.basicConfig(level=logging.CRITICAL)
for _lg in ("", "WoldVirtualP2P3D", "RFENRN1", "LC", "urllib3", "ENRN", "SLRN", "RNP"):
    logging.getLogger(_lg).setLevel(logging.CRITICAL)

__version__ = "2026.3.1"
__server_name__ = "CelebroBlockchainServer-BKSVCB"

# Solo para el servidor de demo: permite repetir alta y migración con la misma
# huella o el mismo nick, para poder probar los dos caminos en una misma
# sesión. En producción se queda en False (una cuenta por PC y nick único).
PERMITIR_REPETIR = False

CELEBRO_DIR: Path = Path(__file__).parent.resolve()
ROOT_DIR: Path = CELEBRO_DIR.parent.parent.resolve()
try:
    from STM_CH.STM_herramientas.rutas import PSNRL_DIR as PSNRL_DIR, LEDGER_PATH as LEDGER_PATH
except ImportError:
    try:
        from STM_CH.STM_herramientas.rutas import PSNRL_DIR, LEDGER_PATH
    except ImportError:
        PSNRL_DIR: Path = CELEBRO_DIR / "PSNRL"
        LEDGER_PATH: Path = CELEBRO_DIR / "blockchain_ledger.json"

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from STM_BKCH.stm_bkch1.compat_local import get_conversor_pesos, ConversorRespuestaPesos, get_ipfs_manager, IPFSManager
from SBSTM.SistemasLC.STM_SBTM_2.IALOCAL import (
    ejecutar_flujo_sesion_local as _ialocal_pre_sesion,
    cerrar_sesion_ialocal as _ialocal_cierre,
    MODELOS_DIR as _IALOCAL_MODELOS_DIR,
)
_IALOCAL_DISPONIBLE = True


def _notificar_evento_svix(evento: str, datos: Dict[str, Any]) -> None:
    """Envia un evento clave a Svix sin romper la blockchain si falla."""
    try:
        from STM_SGR.STM_CNX.svix_webhooks import enviar_evento_clave
        enviar_evento_clave(evento, datos)
    except Exception as exc:
        logging.getLogger(__name__).warning("Webhook Svix omitido (%s): %s", evento, exc)


class BloqueNeuronal:
    """Representa un bloque inmutable de la cadena de bloques de Celebro."""

    def __init__(
        self, indice: int, hash_previo: str, transacciones: List[Dict[str, Any]],
        estado_neuronal: Optional[Dict[str, Any]] = None, dificultad: int = 2,
        nonce: int = 0, hash_existente: Optional[str] = None,
        merkle_root_existente: Optional[str] = None,
    ) -> None:
        self.indice = indice
        self.hash_previo = hash_previo
        self.transacciones = transacciones
        self.estado_neuronal = estado_neuronal or {}
        self.dificultad = dificultad
        self.nonce = nonce
        self.merkle_root = merkle_root_existente or self.calcular_merkle_root()
        self.hash_bloque = hash_existente or self.calcular_hash()

    def calcular_merkle_root(self) -> str:
        """Calcula la raiz de Merkle de las transacciones incluidas en el bloque."""
        if not self.transacciones:
            return hashlib.sha256(b"empty_block_celebro_2026").hexdigest()
        hashes = [
            hashlib.sha256(json.dumps(tx, sort_keys=True).encode("utf-8")).hexdigest()
            for tx in self.transacciones
        ]
        while len(hashes) > 1:
            if len(hashes) % 2 != 0:
                hashes.append(hashes[-1])
            hashes = [
                hashlib.sha256((h1 + h2).encode("utf-8")).hexdigest()
                for h1, h2 in zip(hashes[0::2], hashes[1::2])
            ]
        return hashes[0]

    def calcular_hash(self) -> str:
        """Calcula el doble hash SHA-256 inmutable de la cabecera."""
        cabecera = {
            "indice": self.indice, "hash_previo": self.hash_previo,
            "merkle_root": self.merkle_root, "dificultad": self.dificultad, "nonce": self.nonce,
        }
        serializado = json.dumps(cabecera, sort_keys=True).encode("utf-8")
        return hashlib.sha256(hashlib.sha256(serializado).digest()).hexdigest()

    def minar_bloque(self, max_iteraciones: int = 500000) -> bool:
        """Realiza el minado por prueba de trabajo/aprendizaje adaptativo con serializacion acelerada."""
        prefijo = "0" * self.dificultad
        self.merkle_root = self.calcular_merkle_root()
        prefix = f'{{"dificultad": {self.dificultad}, "hash_previo": "{self.hash_previo}", "indice": {self.indice}, "merkle_root": "{self.merkle_root}", "nonce": '.encode("ascii")
        for _ in range(max_iteraciones):
            ser = prefix + str(self.nonce).encode("ascii") + b"}"
            h = hashlib.sha256(hashlib.sha256(ser).digest()).hexdigest()
            if h.startswith(prefijo):
                self.hash_bloque = h
                return True
            self.nonce += 1
        return False

    def to_dict(self) -> Dict[str, Any]:
        """Exporta el bloque completo a un diccionario serializable."""
        return {
            "indice": self.indice, "hash_bloque": self.hash_bloque,
            "hash_previo": self.hash_previo, "merkle_root": self.merkle_root,
            "dificultad": self.dificultad, "nonce": self.nonce,
            "total_transacciones": len(self.transacciones),
            "transacciones": self.transacciones, "estado_neuronal": self.estado_neuronal,
        }


class CelebroBlockchain:
    """Motor central de la Blockchain neuronal con transformacion sinaptica e IPFS."""

    # Cuota SMTPLC por ubicacion fisica (hash de cluster; nunca la ubicacion cruda).
    # 3 cuentas por ubicacion admite hogares legitimos; el cooldown de 72 h frena
    # las rafagas automatizadas aunque no se alcance el tope.
    CUOTA_MAX_CUENTAS_POR_UBICACION = 3
    CUOTA_COOLDOWN_UBICACION_SEG = 72 * 3600

    def __init__(self, dificultad: int = 2) -> None:
        self.dificultad = dificultad
        self.cadena: List[BloqueNeuronal] = []
        self.transacciones_pendientes: List[Dict[str, Any]] = []
        self.lock = threading.Lock()
        self.conversor: ConversorRespuestaPesos = get_conversor_pesos()
        self.ipfs_mgr: IPFSManager = get_ipfs_manager()
        self.actualizador_activo = False
        self._hilo_actualizador: Optional[threading.Thread] = None
        self._inicializar_o_cargar_cadena()

    def _inicializar_o_cargar_cadena(self) -> None:
        """Carga el ledger previo desde disco o forja el bloque genesis."""
        if LEDGER_PATH.exists():
            try:
                with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                bloques_cargados = []
                for b in raw.get("cadena", []):
                    bloque = BloqueNeuronal(
                        indice=b["indice"], hash_previo=b["hash_previo"],
                        transacciones=b.get("transacciones", []),
                        estado_neuronal=b.get("estado_neuronal", {}),
                        dificultad=b.get("dificultad", self.dificultad), nonce=b.get("nonce", 0),
                        hash_existente=b.get("hash_bloque"),
                        merkle_root_existente=b.get("merkle_root"),
                    )
                    bloques_cargados.append(bloque)
                if bloques_cargados:
                    self.cadena = bloques_cargados
                    return
            except Exception: pass
        self._crear_bloque_genesis()

    def _crear_bloque_genesis(self) -> None:
        """Forja el bloque 0 inicial con metadatos del cluster Celebro 2026."""
        estado_inicial = {
            "total_neuronas": len(self.conversor.neuronas),
            "capas": ["ENRN", "RF_SL", "RF_EN", "RNP", "SLRN"],
            "version_cluster": __version__, "consenso": "Proof-of-Neural-Learning (PoNL)",
        }
        tx_genesis = {
            "tipo": "GENESIS_COGNITIVO", "emisor": "SYSTEM_CELEBRO", "receptor": "CLUSTER_P2P",
            "descripcion": "Arranque formal de la blockchain neuronal WoldVirtualP2P3D",
            "hash_semilla": hashlib.sha256(b"genesis_seed_2026").hexdigest(),
        }
        genesis = BloqueNeuronal(
            indice=0, hash_previo="0" * 64, transacciones=[tx_genesis],
            estado_neuronal=estado_inicial, dificultad=1,
        )
        genesis.minar_bloque()
        self.cadena = [genesis]
        self.guardar_ledger()

    def obtener_ultimo_bloque(self) -> BloqueNeuronal:
        """Retorna el ultimo bloque confirmado de la cadena."""
        return self.cadena[-1]

    def agregar_transaccion(
        self, tipo: str, emisor: str, receptor: str, datos: Dict[str, Any],
        cid_ipfs: Optional[str] = None,
    ) -> int:
        """Anade una nueva transaccion al pool de espera con validacion criptografica."""
        with self.lock:
            tx = {
                "id_tx": hashlib.sha256(f"{emisor}:{receptor}:{time.time_ns()}".encode()).hexdigest()[:16],
                "tipo": tipo, "emisor": emisor, "receptor": receptor,
                "cid_ipfs": cid_ipfs or "", "datos": datos,
            }
            self.transacciones_pendientes.append(tx)
            return self.obtener_ultimo_bloque().indice + 1

    @staticmethod
    def validar_huella(huella: Any) -> Optional[str]:
        """Valida la huella de maquina: el UUID de identidad que genera Godot
        (Identidad.asegurar_identidad), 32 caracteres hexadecimales. Devuelve la
        huella normalizada a minusculas o None si no es valida."""
        if not isinstance(huella, str):
            return None
        h = huella.strip()
        if len(h) != 32:
            return None
        if any(c not in "0123456789abcdefABCDEF" for c in h):
            return None
        return h.lower()

    @staticmethod
    def validar_ubicacion_hash(ubicacion_hash: Any) -> Optional[str]:
        """Valida el hash de cluster de ubicacion fisica (SMTPLC): SHA-256 de
        64 hex que calcula el cliente (LocationFingerprinter.ComputeLocationClusterHash).
        Devuelve el hash normalizado a minusculas, "" si no se envia (campo opcional)
        o None si es invalido. Nunca se recibe la ubicacion cruda, solo su hash."""
        if ubicacion_hash is None or (isinstance(ubicacion_hash, str) and not ubicacion_hash.strip()):
            return ""
        if not isinstance(ubicacion_hash, str):
            return None
        h = ubicacion_hash.strip()
        if len(h) != 64:
            return None
        if any(c not in "0123456789abcdefABCDEF" for c in h):
            return None
        return h.lower()

    def alta_cuenta(self, nick: str, huella: str, ubicacion_hash: str = "") -> Dict[str, Any]:
        """Registra una cuenta nueva: un bloque ALTA_CUENTA = un hash unico de cuenta.

        Contrato F9: una cuenta por PC registrado. La huella cruda del equipo no se
        escribe en la cadena; solo viaja su compromiso (doble SHA-256). El campo
        opcional ubicacion_hash es el hash de cluster fisico (SMTPLC) y se guarda
        tal cual (ya hasheado) para la cuota por ubicacion. El hash de cuenta
        devuelto es el hash del bloque minado y sirve en este PC o en cualquier otro
        desde el que el jugador se conecte.
        """
        nick = str(nick or "").strip()
        if not 10 <= len(nick) <= 15:
            return {"codigo": 422, "error": "El nick debe tener entre 10 y 15 letras."}
        huella_norm = self.validar_huella(huella)
        if not huella_norm:
            return {"codigo": 422, "error": "Huella de maquina invalida: debe ser el UUID de identidad (32 hexadecimales)."}
        ubicacion_norm = self.validar_ubicacion_hash(ubicacion_hash)
        if ubicacion_norm is None:
            return {"codigo": 422, "error": "ubicacion_hash invalido: debe ser un SHA-256 de 64 hexadecimales."}
        compromiso = hashlib.sha256(hashlib.sha256(huella_norm.encode("utf-8")).digest()).hexdigest()
        with self.lock:
            if not PERMITIR_REPETIR and self._buscar_cuenta_por_huella(compromiso):
                return {"codigo": 409, "error": "Este PC ya tiene una cuenta registrada (un bloque por PC)."}
            if not PERMITIR_REPETIR and self._buscar_cuenta_por_nick(nick):
                return {"codigo": 409, "error": "Ese nick ya esta registrado en la cadena."}
            error_ubicacion = self._cuota_ubicacion(ubicacion_norm)
            if error_ubicacion:
                return error_ubicacion
        datos_tx = {
            "nick": nick,
            "huella_comprometida": compromiso,
            "ubicacion_hash": ubicacion_norm,
            "fecha_alta": time.strftime("%Y-%m-%d %H:%M:%S"),
            "alta_ts": time.time(),
        }
        self.agregar_transaccion(
            tipo="ALTA_CUENTA", emisor="BKSVCB", receptor=nick, datos=datos_tx,
        )
        bloque = self.minar_transacciones_pendientes()
        if not bloque:
            return {"codigo": 500, "error": "No se pudo minar el bloque de cuenta."}
        _notificar_evento_svix("cuenta.creada", {
            "nick": nick, "cuenta_hash": bloque.hash_bloque,
            "indice_bloque": bloque.indice,
        })
        return {
            "codigo": 201, "nick": nick, "cuenta_hash": bloque.hash_bloque,
            "indice_bloque": bloque.indice, "bloque": bloque.to_dict(),
        }

    def migrar_cuenta(self, nick: str, huella: str, ubicacion_hash: str = "",
                      prueba: str = "") -> Dict[str, Any]:
        """Migra una cuenta antigua (llave + hash PC + semilla) al nuevo sistema de hash único.

        Busca si existe una cuenta antigua con la huella dada y, si no existe una cuenta
        nueva con esa huella, crea un bloque MIGRACION_CUENTA que genera el hash único.
        Esto permite sustituir el sistema antiguo por el nuevo sin perder la identidad.
