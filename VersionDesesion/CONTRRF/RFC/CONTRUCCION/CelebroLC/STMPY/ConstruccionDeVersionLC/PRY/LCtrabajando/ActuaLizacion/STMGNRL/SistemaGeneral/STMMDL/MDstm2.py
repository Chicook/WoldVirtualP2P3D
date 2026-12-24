"""[ES] Módulo de gestión de entorno seguro y orquestación cognitiva de LucIA.
[EN] Secure environment management and LucIA cognitive orchestration module.

[ES]
Proporciona:
  - ``GestorEntornoSeguro``: Carga aislada de variables desde ``.env`` y
    obtención segura de la clave de OpenRouter.
  - ``OrquestadorSistemaLucIA``: Orquestador maestro que integra blockchain
    ``BKSVCB``, sesión P2P ``SNSBSTNPRB``, ``IAFREE``/``IALOCAL``, ``STYLOS``,
    ``Comunidad`` y las 50 neuronas.
  - ``ContextoOrquestadorLucIA``: Gestor de contexto (``with``) para pruebas e
    invocación programática.

Listo para importar (sin efectos secundarios al importar):
    from STMMDL.MDstm2 import (
        GestorEntornoSeguro,
        OrquestadorSistemaLucIA,
        ContextoOrquestadorLucIA,
    )

[EN]
Provides:
  - ``GestorEntornoSeguro``: Isolated ``.env`` variable loader and OpenRouter
    API key retrieval.
  - ``OrquestadorSistemaLucIA``: Master orchestrator integrating ``BKSVCB``
    blockchain, ``SNSBSTNPRB`` P2P session, ``IAFREE``/``IALOCAL``, ``STYLOS``,
    ``Comunidad``, and the 50-neuron network.
  - ``ContextoOrquestadorLucIA``: Context manager (``with``) for testing and
    programmatic invocation.
"""

from __future__ import annotations

import atexit
import logging
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

try:
    from .MDstm1 import Comunidad
except ImportError:
    Comunidad = None  # type: ignore[assignment,misc]

__all__ = [
    "GestorEntornoSeguro",
    "OrquestadorSistemaLucIA",
    "ContextoOrquestadorLucIA",
    "logger",
]

logger = logging.getLogger("WoldVirtualP2P3D.STMGNRL.LucIAComandos")

# --------------------------------------------------------------------------- #
# [ES] Valores por defecto seguros para importación aislada                   #
# [EN] Safe default values for standalone/isolated import                     #
# --------------------------------------------------------------------------- #
_GNRL_DIR: Path = Path(__file__).resolve().parents[1]
_SRC_DIR: Path = _GNRL_DIR.parent.parent
ENV_FILE: Path = next(
    (c for c in (_GNRL_DIR / ".env", _SRC_DIR / ".env") if c.exists()),
    _SRC_DIR / ".env",
)
STM_RFC_DIR: Path = Path(__file__).resolve().parents[5] / "STM_RFC"

_MEMORIA_DISPONIBLE: bool = False
_VOZ_DISPONIBLE: bool = False
_VOZ_MOTIVO: str = ""
_WATCHDOG_DISPONIBLE: bool = False
_RPLC_DISPONIBLE: bool = False
_RFPRMN_DISPONIBLE: bool = False
_COMANDOS_RFPRMN: Dict[str, str] = {}

get_openrouter_vault_key: Callable[[], str] = lambda: ""
confirmar_vault_openrouter: Callable[[], None] = lambda: None
registrar_key_vault_openrouter: Callable[[], None] = lambda: None
get_memoria: Optional[Callable[[str], Any]] = None
get_cliente_iafree: Optional[Callable[[], Any]] = None
get_gestor_ialocal: Optional[Callable[[], Any]] = None
obtener_componentes_blockchain: Optional[Callable[[], Any]] = None
obtener_conversor_pesos_blockchain: Optional[Callable[[], Any]] = None
instanciar_sesion_p2p: Optional[Callable[[], Any]] = None
reprocesar_con_metricas: Optional[Callable[[str, Dict[str, Any]], Any]] = None
_arrancar_watchdog: Optional[Callable[..., None]] = None
_hablar_voz: Optional[Callable[..., None]] = None
_RFPRMN: Any = None
LucIAConstructor: Any = None
EstiloTerminalLucIA: Any = None
GestorJSONLucIA: Any = None
GestorHRTLucIA: Any = None
banner_bienvenida: Optional[Callable[[str, str], None]] = None
formatear_respuesta_lucia: Optional[Callable[..., None]] = None
badge_turno: Optional[Callable[..., None]] = None
panel_ayuda_comandos: Optional[Callable[[], None]] = None
limpiar_rutas_stmch: Callable[[], Dict[str, Any]] = lambda: {"borrados": 0}
# [ES] Clase CelebroLC de mainLCSTM.py (fuente de CelebroLC.Chat).
# [EN] CelebroLC class from mainLCSTM.py (source of CelebroLC.Chat).
CelebroLC: Any = None


def configurar_dependencias(**deps: Any) -> None:
    """[ES] Inyecta dependencias reales desde ``mainLCSTM.py`` en ``MDstm2``.
    [EN] Injects real dependencies from ``mainLCSTM.py`` into ``MDstm2``.
    """
    g = globals()
    for nombre, valor in deps.items():
        if nombre in g and valor is not None:
            g[nombre] = valor


class SelectorModelos:
    """[ES] Clase base mínima para selección de modelos cuando se importa de forma aislada.
    [EN] Minimal base class for model selection when imported standalone.
    """

    def listar_modelos_gratuitos(self) -> None:
        """[ES] Muestra los modelos gratuitos disponibles si el catálogo está cargado.
        [EN] Displays available free models when the catalog is loaded.
        """
        print("  [IAFREE] Catálogo de modelos no cargado en modo aislado.")


class GestorEntornoSeguro:
    """[ES] Carga y gestiona de forma aislada credenciales y rutas desde ``.env``.
    [EN] Loads and manages credentials and paths from ``.env`` in isolation.
    """

    @staticmethod
    def cargar_variables(ruta_env: Path = ENV_FILE) -> Dict[str, str]:
        """[ES] Lee un archivo ``.env`` y exporta sus pares clave=valor a ``os.environ``.
        [EN] Reads a ``.env`` file and exports its key=value pairs into ``os.environ``.
        """
        variables: Dict[str, str] = {}
        if not ruta_env.exists():
            return variables
        try:
            for linea in ruta_env.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                limpia = linea.strip().lstrip("\ufeff")
                if limpia and not limpia.startswith("#") and "=" in limpia:
                    k, _, v = limpia.partition("=")
                    clave, valor = k.strip(), v.strip().strip("'\"")
                    variables[clave] = valor
                    os.environ[clave] = valor
        except Exception as err:
            sys.stderr.write(f"[mainLCSTM] Advertencia leyendo .env: {err}\n")
        return variables

    @classmethod
    def obtener_openrouter_key(cls) -> str:
        """[ES] Obtiene la API key de OpenRouter desde el vault o desde ``.env``/entorno.
        [EN] Retrieves the OpenRouter API key from the vault or ``.env``/environment.
        """
        k = get_openrouter_vault_key()
        if k:
            return k
        return cls.cargar_variables().get(
            "OPENROUTER_API_KEY",
            os.getenv("OPENROUTER_API_KEY", ""),
        ).strip()


class OrquestadorSistemaLucIA(SelectorModelos):
    """[ES] Orquestador maestro que integra BKSVCB, SNSBSTNPRB, IAFREE, STYLOS y las 50 neuronas.
    [EN] Master orchestrator integrating BKSVCB, SNSBSTNPRB, IAFREE, STYLOS, and the 50 neurons.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.servidor_bks: Any = None
        self.conversor_psn: Any = None
        self.sesion_p2p: Any = None
        self.cliente_iafree: Any = None
        self.subsistema_neural: Any = None
        self.subsistema_evolutivo: Any = None
        self.gestor_json: Any = None
        self.gestor_hrts: Any = None
        self.activa: bool = False
        self.turno_actual: int = 0
        self.sesion_id: str = f"LUCIA_{time.strftime('%Y%m%d_%H%M%S')}"
        self.memoria: Any = (
            get_memoria(self.sesion_id)
            if _MEMORIA_DISPONIBLE and get_memoria
            else None
        )
        self.constructor_lucia: Any = (
            LucIAConstructor() if LucIAConstructor is not None else None
        )
        self.comunidad: Any = Comunidad() if Comunidad is not None else None
        # [ES] Persistencia de la conversacion en CelebroLC/Chat/LCchat_<uuid>.md.
        # [EN] Conversation persistence in CelebroLC/Chat/LCchat_<uuid>.md.
        self.chat_lc: Any = None
        if CelebroLC is not None:
            try:
                self.chat_lc = CelebroLC.Chat()
            except Exception:
                self.chat_lc = None
        atexit.register(self.cerrar_sistema)

    # ------------------------------------------------------------------ #
    # [ES] Helpers internos unificados / [EN] Unified internal helpers     #
    # ------------------------------------------------------------------ #

    def _atender_constructor(self, texto: str) -> bool:
        """[ES] Delega al constructor automático si aplica; devuelve True si fue atendido.
        [EN] Delegates to the automatic constructor if applicable; returns True if handled.
        """
        if self.constructor_lucia is None:
            return False
        construccion = self.constructor_lucia.atender(texto)
        if construccion is not None:
            print(construccion.get("texto", ""))
            return True
        return False

    @staticmethod
    def _inicializar_subsistema_opcional(
        etiqueta: str,
        fn: Callable[[], None],
    ) -> None:
        """[ES] Ejecuta la inicialización de un subsistema opcional capturando errores.
        [EN] Runs optional subsystem initialization while catching and reporting errors.
        """
        try:
            fn()
        except Exception as err:
            print(f"  {etiqueta}: \033[38;5;214mAVISO ({err})\033[0m")

    def preparar_constructor_automatico(self) -> None:
        """[ES] LucIA crea sus jerarquías sola al arrancar, sin que se lo pidan.
        [EN] LucIA automatically builds its base hierarchies on startup.
        """
        if self.constructor_lucia is None or not self.constructor_lucia.disponible:
            print("  [CTOR] Constructor LucIA     : NO DISPONIBLE")
            return
        print("  [CTOR] Constructor LucIA     : ACTIVO | src (solo carpetas)")
        resultado = self.constructor_lucia.construir_base()
        if not resultado.get("ok"):
            print(
                f"  [CTOR] Construcción automática: AVISO "
                f"({resultado.get('motivo', 'sin detalle')})"
            )
            return

        crudo = resultado.get("resultado") or {}
        total = crudo.get("total", 0)
        print(f"  [CTOR] Construcción automática: OK | {total} carpetas | src")
        red = crudo.get("red_general") or {}
        if red.get("omitida"):
            print("  [CTOR] Cálculo neuronal   : OMITIDO")
        elif red.get("ok"):
            diag = red.get("diagnostico") or {}
            print(
                f"  [CTOR] Cálculo neuronal   : OK | "
                f"modo={diag.get('modo', '?')} | "
                f"{diag.get('neurona_enrn', '?')} -> "
                f"{diag.get('neurona_rfen', '?')}"
            )
        else:
            print(
                f"  [CTOR] Cálculo neuronal   : AVISO "
                f"({red.get('error', 'sin detalle')})"
            )

    @staticmethod
    def _contexto_capacidades(prompt: str) -> str:
        """[ES] Refuerza en el mensaje que LC_constructor ya existe y está activo.
        [EN] Reinforces in the prompt that LC_constructor is active and operational.
        """
        claves = (
            "constructor",
            "refactoriz",
            "modulo nuevo",
            "módulo nuevo",
            "auto-refactor",
            "auto refactor",
        )
        if not any(clave in prompt.lower() for clave in claves):
            return prompt
        return (
            "[ESTADO REAL DEL SISTEMA: Tienes LC_constructor EN CONSTRUCCIÓN y "
            "ya operativo; crea automáticamente las jerarquías src, RedNeuronal "
            "y MTBGT y será la base de tu auto-refactor. Reconoce esta capacidad; "
            "no la niegues ni digas que no estás construyendo ese módulo.]\n"
            + prompt
        )

    def inicializar_subsistemas(self) -> bool:
        """[ES] Inicializa en secuencia la blockchain, transductor, IAFREE y credenciales.
        [EN] Sequentially initializes blockchain, transducer, IAFREE, and credentials.
        """
        GestorEntornoSeguro.cargar_variables()
        if hasattr(sys.stdin, "isatty") and sys.stdin.isatty():
            confirmar_vault_openrouter()
        if get_cliente_iafree is not None:
            self.cliente_iafree = get_cliente_iafree()
            modelo_ini = self.cliente_iafree.gestor.obtener_modelo_activo()["id"]
        else:
