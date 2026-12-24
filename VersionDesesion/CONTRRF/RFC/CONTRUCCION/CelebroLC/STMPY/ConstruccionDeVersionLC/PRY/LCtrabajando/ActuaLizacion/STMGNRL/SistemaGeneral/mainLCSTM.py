'\nmainLCSTM.py - Orquestador Central del Sistema Cognitivo LucIA (WoldVirtualP2P3D 2026)\n=====================================================================================\nCoordinacion maestro: Blockchain BKSVCB, Sesion P2P, IAFREE ($0.00), STYLOS y RPLC.\n'

from __future__ import annotations
import atexit
import json
import logging
import os
import signal
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Final, List, Optional, Tuple, Union

# -----------------------------------------------------------------------------
# [ES] Confinamiento de Bytecode: Redirigir __pycache__ hacia .dev/pycache
#      Evita crear carpetas __pycache__ dentro de src/ y centraliza la caché en .dev.
# [EN] Bytecode Confinement: Redirect __pycache__ into .dev/pycache
#      Prevents creating __pycache__ folders inside src/ and centralizes cache in .dev.
# -----------------------------------------------------------------------------

_DEV_DIR_CANONICAL: Final[Path] = Path(__file__).resolve().parents[4] / ".dev"
_DEV_PYCACHE_DIR: Final[Path] = _DEV_DIR_CANONICAL / "pycache"
try:
    _DEV_PYCACHE_DIR.mkdir(parents=True, exist_ok=True)
    sys.pycache_prefix = str(_DEV_PYCACHE_DIR)
    os.environ["PYTHONPYCACHEPREFIX"] = str(_DEV_PYCACHE_DIR)
except Exception:
    pass

_LOCAL_PYCACHE_DIR: Final[Path] = Path(__file__).resolve().parent / "__pycache__"


def _limpiar_pycache_local(local_cache: Path = _LOCAL_PYCACHE_DIR) -> None:
    """[ES] Limpia __pycache__ local si se creó antes de fijar sys.pycache_prefix.
    [EN] Cleans up local __pycache__ if created before sys.pycache_prefix took effect.
    """
    if local_cache.is_dir():
        import shutil
        try:
            shutil.rmtree(local_cache, ignore_errors=True)
        except Exception:
            pass

_limpiar_pycache_local()
atexit.register(_limpiar_pycache_local)

_GNRL_DIR_INIT = str(Path(__file__).resolve().parent)
if _GNRL_DIR_INIT not in sys.path:
    sys.path.insert(0, _GNRL_DIR_INIT)
from STMMDL.MDstm1 import Comunidad, LcStm

class SistemaHubComunidad:
    """[ES] Contenedor de integración del módulo ``STMMDL.MDstm1`` en ``mainLCSTM.py``.
    Centraliza la instanciación, arranque y parada coordinada del Hub (``LcStm``,
    puerto 9875) y del gestor de comunidad P2P (``Comunidad``, puerto 9876).

    [EN] Integration wrapper for ``STMMDL.MDstm1`` inside ``mainLCSTM.py``.
    Centralizes coordinated instantiation, startup, and shutdown of the Hub
    (``LcStm``, port 9875) and the P2P community manager (``Comunidad``, port 9876).
    """

    def __init__(
        self,
        host: str = LcStm.HOST_SOCKET,
        puerto_hub: int = LcStm.PUERTO_SOCKET,
        puerto_comunidad: int = Comunidad.PUERTO_DEFAULT,
    ) -> None:
        self.hub: LcStm = LcStm(host=host, puerto=puerto_hub)
        self.comunidad: Comunidad = self.hub.conectar_comunidad(
            host=host,
            puerto=puerto_comunidad,
            arrancar_servidor=False,
        )

    def iniciar(self, arrancar_sockets: bool = False) -> Dict[str, Any]:
        """[ES] Conecta los subsistemas y, opcionalmente, arranca ambos servidores NDJSON.
        [EN] Connects subsystems and optionally starts both NDJSON servers.
        """
        self.hub.conectar_subsistemas()
        res_hub = self.hub.arrancar_servidor() if arrancar_sockets else {"ok": True, "activo": False}
        res_com = self.comunidad.arrancar_servidor() if arrancar_sockets else {"ok": True, "activo": False}
        return {"hub": res_hub, "comunidad": res_com, "cableado": self.hub.estado_cableado()}

    def detener(self) -> None:
        """[ES] Detiene de forma segura los servidores socket del Hub y de Comunidad.
        [EN] Safely stops both the Hub and Comunidad socket servers.
        """
        self.hub.parar_servidor()
        self.comunidad.parar_servidor()


CURRENT_FILE: Final[Path] = Path(__file__).resolve()
GNRL_DIR: Final[Path] = CURRENT_FILE.parent
SRC_DIR: Final[Path] = GNRL_DIR.parent.parent
ROOT_DIR: Final[Path] = SRC_DIR.parent
CONTRRF_DIR: Final[Path] = CURRENT_FILE.parents[4]
ENV_FILE: Final[Path] = next((c for c in (GNRL_DIR / ".env", SRC_DIR / ".env", ROOT_DIR / ".env") if c.exists()), SRC_DIR / ".env")
CELEBRO_DIR: Final[Path] = SRC_DIR / "STM_CH"
PSNRL_DIR: Final[Path] = CELEBRO_DIR / "PSNRL"
CMFG_DIR: Final[Path] = SRC_DIR
SBSTM_DIR: Final[Path] = SRC_DIR / "SBSTM"
STM_RFC_DIR: Final[Path] = CONTRRF_DIR / "STM_RFC"
for _p in (GNRL_DIR, SRC_DIR, STM_RFC_DIR, ROOT_DIR, CONTRRF_DIR):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

try:
    from ._imports import (
        init_stmch_rutas,
        RFPRMN_DISPONIBLE as _RFPRMN_DISPONIBLE,
        modulo_rfprmn as _RFPRMN,
        ClienteIAFree,
        get_cliente_iafree,
        ColoresLucIA,
        EstiloTerminalLucIA,
        Glifos,
        badge_turno,
        banner_bienvenida,
        formatear_respuesta_lucia,
        panel_ayuda_comandos,
        RPLC_DISPONIBLE as _RPLC_DISPONIBLE,
        get_procesador_rplc,
        reprocesar_con_metricas,
        VOZ_DISPONIBLE as _VOZ_DISPONIBLE,
        VOZ_MOTIVO as _VOZ_MOTIVO,
        hablar_voz as _hablar_voz,
        cancelar_voz as _cancelar_voz,
        prosodia_voz as _prosodia_voz,
        SelectorModelos,
        GestorHRTLucIA,
        GestorJSONLucIA,
        get_gestor_ialocal,
        WATCHDOG_DISPONIBLE as _WATCHDOG_DISPONIBLE,
        arrancar_watchdog as _arrancar_watchdog,
        MEMORIA_DISPONIBLE as _MEMORIA_DISPONIBLE,
        MemoriaSesion,
        get_memoria,
        get_openrouter_vault_key,
        confirmar_vault_openrouter,
        registrar_key_vault_openrouter,
        obtener_componentes_blockchain,
        obtener_conversor_pesos_blockchain,
        instanciar_sesion_p2p,
        limpiar_rutas_stmch,
        importar_agente,
        importar_constructor,
    )
except (ImportError, ValueError):
    from STMGNRL.SistemaGeneral._imports import (
        init_stmch_rutas,
        RFPRMN_DISPONIBLE as _RFPRMN_DISPONIBLE,
        modulo_rfprmn as _RFPRMN,
        ClienteIAFree,
        get_cliente_iafree,
        ColoresLucIA,
        EstiloTerminalLucIA,
        Glifos,
        badge_turno,
        banner_bienvenida,
        formatear_respuesta_lucia,
        panel_ayuda_comandos,
        RPLC_DISPONIBLE as _RPLC_DISPONIBLE,
        get_procesador_rplc,
        reprocesar_con_metricas,
        VOZ_DISPONIBLE as _VOZ_DISPONIBLE,
        VOZ_MOTIVO as _VOZ_MOTIVO,
        hablar_voz as _hablar_voz,
        cancelar_voz as _cancelar_voz,
        prosodia_voz as _prosodia_voz,
        SelectorModelos,
        GestorHRTLucIA,
        GestorJSONLucIA,
        get_gestor_ialocal,
        WATCHDOG_DISPONIBLE as _WATCHDOG_DISPONIBLE,
        arrancar_watchdog as _arrancar_watchdog,
        MEMORIA_DISPONIBLE as _MEMORIA_DISPONIBLE,
        MemoriaSesion,
        get_memoria,
        get_openrouter_vault_key,
        confirmar_vault_openrouter,
        registrar_key_vault_openrouter,
        obtener_componentes_blockchain,
        obtener_conversor_pesos_blockchain,
        instanciar_sesion_p2p,
        limpiar_rutas_stmch,
        importar_agente,
        importar_constructor,
    )

init_stmch_rutas()


_COMANDOS_RFPRMN: Final[Dict[str, str]] = {"crear carpeta": "comando_crear_carpeta", "crear archivo": "comando_crear_archivo", "refactorizar": "comando_refactorizar", "actualizar": "actualizar", "enviar": "comando_enviar", "ia local": "comando_ia_local", "cerrar": "cerrar"}

try:
    for _flujo in (sys.stdout, sys.stderr):
        _reconfigurar = getattr(_flujo, "reconfigure", None)
        if _reconfigurar is not None:
            _reconfigurar(encoding="utf-8", errors="replace")
except Exception:
    pass

logging.basicConfig(level=logging.CRITICAL)
for _log_name in ("", "WoldVirtualP2P3D", "LC", "urllib3", "ENRN", "SLRN", "RNP", "httpx"):
    logging.getLogger(_log_name).setLevel(logging.CRITICAL)


from STMMDL.MDstm2 import (
    ContextoOrquestadorLucIA as _ContextoOrquestadorLucIA,
    GestorEntornoSeguro as _GestorEntornoSeguro,
    OrquestadorSistemaLucIA,
    logger,
)

class CelebroLC:
    """[ES] Puente entre ``mainLCSTM.py`` y el modulo principal ``BKLC.py`` de
    ``CelebroLC/STMPY``. Importa BKLC por ruta, desvia los pesos que genera
    mainLCSTM (conversor PSNRCV y ledger blockchain) hacia
    ``CelebroLC/STMPY/ConsTructorBKPRCN/PSNRLS`` y aplica el flujo de BKLC:
    contexto -> pesos -> entrenamiento -> PSNRLS -> salida -> informe y bloque
    en terminal.

    [EN] Bridge between ``mainLCSTM.py`` and the main ``BKLC.py`` module of
    ``CelebroLC/STMPY``. Loads BKLC by path, diverts the weights generated by
    mainLCSTM (PSNRCV converter and blockchain ledger) to
    ``CelebroLC/STMPY/ConsTructorBKPRCN/PSNRLS`` and applies the BKLC flow:
    context -> weights -> training -> PSNRLS -> output -> report and block
    in the terminal.
    """

    BKLC_RUTA: Final[Path] = CONTRRF_DIR / "CelebroLC" / "STMPY" / "BKLC.py"
    PSNRLS_DIR: Final[Path] = (CONTRRF_DIR / "CelebroLC" / "STMPY"
                               / "ConsTructorBKPRCN" / "PSNRLS")
    _modulo_bklc: Any = None

    @classmethod
    def importar_bklc(cls) -> Any:
        """[ES] Carga ``BKLC.py`` por ruta y devuelve el modulo (una sola vez).
        [EN] Loads ``BKLC.py`` by path and returns the module (once).
        """
        if cls._modulo_bklc is not None:
            return cls._modulo_bklc
        if not cls.BKLC_RUTA.is_file():
            raise FileNotFoundError(f"BKLC.py no encontrado: {cls.BKLC_RUTA}")
        import importlib.util
        especificacion = importlib.util.spec_from_file_location(
            "BKLC_STMPY", str(cls.BKLC_RUTA))
        if especificacion is None or especificacion.loader is None:
            raise ImportError(f"No se pudo preparar BKLC.py: {cls.BKLC_RUTA}")
        modulo = importlib.util.module_from_spec(especificacion)
        sys.modules["BKLC_STMPY"] = modulo
        especificacion.loader.exec_module(modulo)
        cls._modulo_bklc = modulo
        return modulo

    def __init__(self) -> None:
        self.modulo = self.importar_bklc()
        self.psnrls = self.PSNRLS_DIR
        self.psnrls.mkdir(parents=True, exist_ok=True)

    def desviar_pesos(self, conversor: Any = None,
                      etiqueta: str = "blockchain_ledger") -> Dict[str, Any]:
        """[ES] Desvia los pesos que genera mainLCSTM hacia PSNRLS.

        Toma el conversor PSNRCV (50 neuronas), redirige su metodo
        ``persistir_pesos_en_psnrl`` para que todo lo que se guarde vaya a
        ``ConsTructorBKPRCN/PSNRLS`` y transduce el ledger blockchain a pesos
        igual que BKSVCB.

        [EN] Diverts the weights generated by mainLCSTM to PSNRLS.
        """
        if conversor is None and obtener_conversor_pesos_blockchain is not None:
            conversor = obtener_conversor_pesos_blockchain()
        if conversor is None:
            return {"ok": False, "motivo": "conversor PSNRCV no disponible"}
        destino = self.PSNRLS_DIR
        destino.mkdir(parents=True, exist_ok=True)
        if not getattr(conversor, "_desviado_psnrls", False):
            original = conversor.persistir_pesos_en_psnrl

            def _persistir_en_psnrls(etiqueta: str = "checkpoint",
                                     psnrl_dir: Any = None,
                                     _original: Any = original,
                                     _destino: Path = destino) -> Any:
                return _original(etiqueta, psnrl_dir=psnrl_dir or _destino)

            try:
                conversor.persistir_pesos_en_psnrl = _persistir_en_psnrls
                conversor._desviado_psnrls = True
            except Exception:
                pass
        # Transduccion del ledger blockchain a pesos (mismo calculo que BKSVCB).
        bloques = 0
        norma = 0.0
        try:
            from STM_CH.STM_herramientas.rutas import LEDGER_PATH as _LEDGER
            ruta_ledger = Path(_LEDGER)
