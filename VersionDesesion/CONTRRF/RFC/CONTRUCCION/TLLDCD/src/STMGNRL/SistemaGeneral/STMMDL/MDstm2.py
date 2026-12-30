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
RevisorLC: Any = None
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
        self.revisor_lc: Any = RevisorLC() if RevisorLC is not None else None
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

    def _atender_revision(self, texto: str) -> bool:
        """[ES] Atiende ``revision LC <directorio>``; devuelve True si fue el comando.
        [EN] Handles ``revision LC <directory>``; returns True if it was the command.
        """
        if self.revisor_lc is None:
            return False
        try:
            if not self.revisor_lc.es_comando(texto):
                return False
        except Exception:
            return False
        directorio = self.revisor_lc.directorio_en(texto)
        if not directorio:
            try:
                directorio = input("Directorio a revisar: ").strip().strip("\"'")
            except (KeyboardInterrupt, EOFError):
                print()
                return True
        if not directorio:
            print("  Uso: revision LC <directorio>")
            return True
        try:
            resultado = self.revisor_lc.analizar(directorio)
        except Exception as error:
            print(f"  [Revision LC] Error: {type(error).__name__}: {error}")
            return True
        print(resultado.get("texto", ""))
        return True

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
            modelo_ini = "openrouter/free"

        if EstiloTerminalLucIA and banner_bienvenida is not None:
            banner_bienvenida(self.sesion_id, modelo_ini)
        else:
            print(f"\n[+] WoldVirtualP2P3D -- LucIA Console 2026 | Mod: {modelo_ini}")

        self.preparar_constructor_automatico()

        if obtener_componentes_blockchain is None or obtener_conversor_pesos_blockchain is None:
            print("  [1/4] Blockchain BKSVCB    : \033[38;5;203mNO DISPONIBLE\033[0m")
            return False

        try:
            get_bks, start_bks = obtener_componentes_blockchain()
            self.servidor_bks = get_bks()
            print(
                f"  [1/4] Blockchain BKSVCB    : \033[38;5;48mACTIVA\033[0m | "
                f"Bloques: \033[38;5;220m{len(self.servidor_bks.cadena)}\033[0m"
            )
            self.servidor_bks.mostrar_cadena_hashes_terminal()
            start_bks(puerto=8545)
        except Exception as e_bks:
            print(f"  [1/4] Blockchain BKSVCB    : \033[38;5;203mERROR ({e_bks})\033[0m")
            return False

        try:
            self.conversor_psn = obtener_conversor_pesos_blockchain()
            num_neu = len(self.conversor_psn.neuronas)
            print(
                f"  [2/4] Conversor PSNRCV     : \033[38;5;48mOK\033[0m | "
                f"Sinapsis: \033[38;5;141m{num_neu} Activas\033[0m"
            )
        except Exception as e_psn:
            print(f"  [2/4] Conversor PSNRCV     : \033[38;5;203mERROR ({e_psn})\033[0m")
            return False

        def _init_ledger() -> None:
            res_t = self.servidor_bks.transformar_ledger_a_pesos_neuronales()
            self.servidor_bks.arrancar_actualizador_red()
            print(
                f"  [3/4] Ledger -> Pesos PSNRL: "
                f"\033[38;5;48m{res_t.get('total_bloques', 0)} bloques\033[0m | "
                f"Norma: \033[38;5;214m{res_t.get('norma_acumulada', 0.0)}\033[0m"
            )

        def _init_p2p() -> None:
            if instanciar_sesion_p2p is None:
                raise RuntimeError("instanciar_sesion_p2p no disponible")
            self.sesion_p2p = instanciar_sesion_p2p()
            print(
                "  [4/4] Sesion SNSBSTNPRB    : \033[38;5;48mACOPLADA\033[0m | "
                "Motor STYLOS: \033[38;5;51mACTIVO\033[0m\n"
            )

        self._inicializar_subsistema_opcional("[3/4] Ledger -> Pesos     ", _init_ledger)
        self._inicializar_subsistema_opcional("[4/4] Sesion SNSBSTNPRB   ", _init_p2p)

        self.gestor_json = GestorJSONLucIA() if GestorJSONLucIA else None
        if self.gestor_json:
            print(f"  [JSON] {self.gestor_json.linea_estado()}")
        self.gestor_hrts = GestorHRTLucIA() if GestorHRTLucIA else None
        if self.gestor_hrts:
            print(f"  [HRTS] {self.gestor_hrts.linea_estado()}")

        try:
            from SBSTM.SistemasLC.STM_SBTM_3.voice_engine import estado_voz as _estado_voz
            print(f"  {_estado_voz()}")
        except Exception as _e_v:
            print(
                f"  [VOZ]  Voz Neuronal LucIA  : "
                f"\033[38;5;203mNO DISPONIBLE ({_VOZ_MOTIVO or _e_v})\033[0m"
            )

        self.activa = True
        if _WATCHDOG_DISPONIBLE and _arrancar_watchdog is not None:
            self._inicializar_subsistema_opcional(
                "[WDG] Watchdog            ",
                lambda: (
                    _arrancar_watchdog(intervalo_s=60.0),
                    print("  [WDG] Watchdog subsistemas : \033[38;5;48mACTIVO\033[0m | Ciclo: 60 s"),
                )[-1],
            )

        def _init_neural() -> None:
            from SBSTM.SistemasLC.STM_SBTM_3.subsistema_neural import get_subsistema_neural
            self.subsistema_neural = get_subsistema_neural(arrancar_socket=True)
            self.subsistema_neural.conectar_main_lcstm(self)
            puerto_sck = self.subsistema_neural.canal_socket.puerto
            print(
                f"  [SBSTM] Subsistema Neural   : \033[38;5;48mACTIVO\033[0m | "
                f"Socket Puerto: \033[38;5;141m{puerto_sck}\033[0m | "
                f"Destino: \033[38;5;220mLCtrabajando\033[0m"
            )

        def _init_evolutivo() -> None:
            from SBSTM.SistemasLC.STM_SBTM_3.subsistema_evolutivo import get_subsistema_evolutivo
            self.subsistema_evolutivo = get_subsistema_evolutivo()
            print(
                "  [SBSTM] Subsistema Evolutivo: \033[38;5;48mACTIVO\033[0m | "
                "4 Fases: \033[38;5;141mAutopoiesis\033[0m"
            )

        def _init_comunidad() -> None:
            if self.comunidad is None:
                raise RuntimeError("Comunidad no disponible")
            res_com = self.comunidad.arrancar_servidor()
            if res_com.get("ok"):
                n_prop = len(self.comunidad._propuestas_index)
                print(
                    f"  [COM]  Comunidad P2P        : \033[38;5;48mACTIVA\033[0m"
                    f" | Puerto: \033[38;5;141m{self.comunidad.puerto}\033[0m"
                    f" | Propuestas: \033[38;5;220m{n_prop}\033[0m"
                )
            else:
                motivo = res_com.get("motivo", "sin detalle")
                print(f"  [COM]  Comunidad P2P        : \033[38;5;214mAVISO ({motivo})\033[0m")

        self._inicializar_subsistema_opcional("[SBSTM] Subsistema Neural  ", _init_neural)
        self._inicializar_subsistema_opcional("[SBSTM] Subsistema Evolutivo", _init_evolutivo)
        self._inicializar_subsistema_opcional("[COM]  Comunidad P2P       ", _init_comunidad)
        return True

    def procesar_turno_dialogo(self, prompt: str, emitir_voz: bool = True) -> None:
        """[ES] Ejecuta el pipeline cognitivo completo por turno a coste cero con renderizado STYLOS:
        1. Pre-procesamiento por las 50 neuronas para tono y estado emocional.
        2. Inferencia local prioritaria (IALOCAL) y OpenRouter :free opcional.
        3. Formateo y presentación de respuesta estilizada.
        4. Asimilación de gradientes Hebbianos en tensores de PSNRL.
        5. Emisión de transacción sináptica a Blockchain BKSVCB y minado automático.

        [EN] Runs the full zero-cost cognitive turn pipeline with STYLOS rendering.
        """
        prompt_original = prompt
        if self._atender_revision(prompt):
            return
        if self._atender_constructor(prompt):
            return

        prompt = self._contexto_capacidades(prompt)
        # [ES] Repasa el .md del chat y lo inyecta para responder coherente.
        # [EN] Reviews the chat .md and injects it for a coherent answer.
        if self.chat_lc is not None:
            try:
                prompt = self.chat_lc.prompt_coherente(prompt)
            except Exception:
                pass
        self.turno_actual += 1
        t_inicio = time.perf_counter()
        estado_previo = self.conversor_psn.procesar_consulta_a_pesos(prompt_original)
        estado_previo["sesion_id"] = self.sesion_id
        respuesta = ""
        modelo_usado = "Reflejo-Interno"

        if get_gestor_ialocal is not None:
            try:
                _rep = reprocesar_con_metricas if _RPLC_DISPONIBLE else None
                respuesta, modelo_usado = get_gestor_ialocal().ciclo(
                    prompt, estado_previo, self.conversor_psn, _rep
                )
            except Exception as e_local:
                print(f"  [IALocal] {e_local} -> probando OpenRouter")

        if not respuesta and self.cliente_iafree and self.cliente_iafree.esta_autenticado():
            resp_txt, mod_id, _lat = self.cliente_iafree.generar_respuesta(
                prompt=prompt,
                contexto_neuronal=estado_previo,
                stream_en_vivo=False,
            )
            if resp_txt and not resp_txt.startswith("[IAFREE]"):
                respuesta = resp_txt
                modelo_usado = mod_id

        if not respuesta:
            # [ES] Sin modelo: responde leyendo el .md (coherente con el historial).
            # [EN] No model: answers reading the .md (coherent with the history).
            if self.chat_lc is not None:
                try:
                    respuesta = self.chat_lc.respuesta_sin_modelo(prompt_original)
                    modelo_usado = "Chat-Memoria-MD"
                except Exception:
                    respuesta = ""
            if not respuesta:
                respuesta = self._generar_reflejo_interno(prompt, estado_previo)
        elif (
            _RPLC_DISPONIBLE
            and reprocesar_con_metricas is not None
            and not modelo_usado.startswith("IALocal")
        ):
            try:
                respuesta, _ = reprocesar_con_metricas(respuesta, estado_previo)
            except Exception:
                pass

        if EstiloTerminalLucIA and formatear_respuesta_lucia is not None:
            formatear_respuesta_lucia(respuesta, modelo=modelo_usado)
        else:
            print(f"\nLucIA [{modelo_usado}] ▶ {respuesta}\n")

        # [ES] Registra el turno en CelebroLC/Chat/LCchat_<uuid>.md.
        # [EN] Records the turn in CelebroLC/Chat/LCchat_<uuid>.md.
        if self.chat_lc is not None:
            try:
                self.chat_lc.registrar(prompt_original, respuesta)
            except Exception:
                pass

        if emitir_voz and _VOZ_DISPONIBLE and _hablar_voz is not None:
            _hablar_voz(respuesta, esperar=False)

        duracion_ms = (time.perf_counter() - t_inicio) * 1000.0
        if self.memoria:
            try:
                self.memoria.registrar_turno(
                    prompt_original,
                    respuesta,
                    tono=estado_previo.get("tono_cognitivo", ""),
                    valencia=float(estado_previo.get("estado_emocional", 0.0)),
                    ms=duracion_ms,
                    modelo=modelo_usado,
                    deriva=float(self.conversor_psn.deriva_acumulada),
                )
            except Exception:
                pass

        threading.Thread(
            target=self._post_turno_async,
            args=(prompt_original, respuesta, modelo_usado, self.turno_actual),
            daemon=True,
        ).start()
        self._imprimir_telemetria_turno(duracion_ms, "async-tx", modelo_usado)

    def _post_turno_async(self, pr: str, resp: str, mod: str, tur: int) -> None:
        try:
            b = self.servidor_bks
            b.registrar_aprendizaje_neural(prompt=pr, respuesta=resp, modelo=f"LucIA-{mod}")
            if tur % 3 == 0:
                b.minar_transacciones_pendientes()
        except Exception:
            pass
        if getattr(self, "subsistema_neural", None):
            try:
                self.subsistema_neural.entrenar_con_vector(
                    f"{pr} -> {resp}",
                    recompensa=1.0,
                    motivo=f"turno_{tur}",
                )
            except Exception:
                pass

    def _generar_reflejo_interno(self, prompt: str, info: Dict[str, Any]) -> str:
        tono = info.get("tono_cognitivo", "reflexivo")
        val = info.get("estado_emocional", 0.0)
        norma = info.get("norma_delta_aplicada", 0.0)
        return (
            f"Estimulo cognitivo asimilado en red distribuida. Tono: **{tono}** | "
            f"Valencia afectiva: `{val:+.3f}` | Delta sinaptico: `{norma:.5f}`.\n"
            "Pesos neuronales sincronizados y activos en persistencia `PSNRL`."
        )

    def _imprimir_telemetria_turno(
        self,
        duracion_ms: float,
        cid: str,
        modelo_id: str,
    ) -> None:
        deriva = self.conversor_psn.deriva_acumulada
        neu = len(self.conversor_psn.neuronas)
        txs = len(self.servidor_bks.transacciones_pendientes)
        if EstiloTerminalLucIA and badge_turno is not None:
            badge_turno(
                turno=self.turno_actual,
                dt=duracion_ms,
                mod=modelo_id,
                der=deriva,
                neu=neu,
                cid=cid,
                txs=txs,
            )
        else:
            print(
                f"  Turno #{self.turno_actual} | {duracion_ms:.0f}ms | "
                f"Mod: {modelo_id} | Deriva: {deriva:.4f} | CID: {cid[:16]}"
            )

    def mostrar_estado_sistema(self) -> None:
        """[ES] Despliega en terminal un reporte detallado del estado de todos los componentes.
        [EN] Displays a detailed terminal report of all system components.
        """
        valida, err = self.servidor_bks.validar_cadena()
        cadena_str = "VALIDA E INMUTABLE" if valida else f"ERROR: {err}"
        mod_act = (
            self.cliente_iafree.gestor.obtener_modelo_activo()["id"]
            if self.cliente_iafree
            else "N/A"
        )
        metricas = self.cliente_iafree.obtener_metricas_consumo() if self.cliente_iafree else {}
        costo_usd = float(metricas.get("costo_acumulado_usd", 0.0))
        datos = {
            "Cadena de Bloques": f"{len(self.servidor_bks.cadena)} bloques [{cadena_str}]",
            "Txs en Espera": str(len(self.servidor_bks.transacciones_pendientes)),
            "Neuronas Activas": f"{len(self.conversor_psn.neuronas)} (ENRN, RF_EN, RF_SL, RNP, SLRN)",
            "Deriva Muon": f"{self.conversor_psn.deriva_acumulada:.6f}",
            "Turnos de Sesion": str(self.turno_actual),
            "Modelo Activo": mod_act,
            "Costo Acumulado": f"${costo_usd:.2f} USD (100% Free)",
            "Comunidad Miembros": str(len(self.comunidad.miembros)) if self.comunidad else "0",
            "Comunidad Presencias": str(len(self.comunidad.ledger_presencia)) if self.comunidad else "0",
            "Comunidad Propuestas": str(len(self.comunidad._propuestas_index)) if self.comunidad else "0",
        }
        if EstiloTerminalLucIA:
            EstiloTerminalLucIA.renderizar_tarjeta_sistema("ESTADO INTEGRAL DE LUCIA (2026)", datos)
            print()
        else:
            for k, v in datos.items():
                print(f"  {k}: {v}")

    def ejecutar_comando_rfprmn(self, comando: str) -> bool:
        """[ES] Ejecuta un comando delegado al módulo RFPRMN.
        [EN] Executes a command delegated to the RFPRMN module.
        """
        if not _RFPRMN_DISPONIBLE or _RFPRMN is None:
            print(f"RFPRMN no esta disponible en: {STM_RFC_DIR / 'RFPRMN.py'}")
            return True
        if comando == "cerrar":
            _RFPRMN.cerrar()
            print("\n\033[38;5;214mIniciando protocolo de salida y sincronizacion...\033[0m")
            return False
        funcion = getattr(_RFPRMN, _COMANDOS_RFPRMN.get(comando, ""), None)
        if callable(funcion):
            try:
                funcion()
            except Exception as error:
                print(f"Error ejecutando '{comando}': {error}")
        else:
            print(f"El comando RFPRMN '{comando}' no esta disponible.")
        return True

    def ejecutar_bucle_interactivo(self) -> None:
        """[ES] Bucle principal de recepción e interpretación de comandos de consola.
        [EN] Main console command reception and interpretation loop.
        """
        while self.activa:
            try:
                entrada = input("\033[38;5;214mLucIA> Tu:\033[0m ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break
            if not entrada:
                continue
            cmd = entrada.lower()
            if cmd in ("salir", "exit", "quit"):
                print("\n\033[38;5;214mIniciando protocolo de salida y sincronizacion...\033[0m")
                break
            if cmd in ("estado", "status"):
                self.mostrar_estado_sistema()
                continue
            if cmd in ("comunidad", "community") and self.comunidad is not None:
                st = self.comunidad._despachar_mensaje({"tipo": "estado"})
                print(
                    f"  \033[38;5;51m[Comunidad]\033[0m"
                    f" Miembros: \033[38;5;220m{st.get('miembros_total', 0)}\033[0m"
                    f" | Pruebas P2P: \033[38;5;141m{st.get('pruebas_presencia', 0)}\033[0m"
                    f" | Propuestas: \033[38;5;48m{st.get('propuestas_indexadas', 0)}\033[0m"
                )
                continue
            if cmd.startswith("propuesta ") and self.comunidad is not None:
                nombre_p = entrada[10:].strip()
                cont_p = self.comunidad.leer_propuesta(nombre_p)
                if cont_p:
                    lineas = cont_p.splitlines()
                    print("\n".join(lineas[:30]))
                    if len(lineas) > 30:
                        print(f"  ... (+{len(lineas) - 30} lineas)")
                else:
                    props = [p["nombre"] for p in self.comunidad.listar_propuestas()]
                    print(f"  Propuesta no encontrada. Disponibles: {props}")
                continue
            if cmd in ("ayuda", "help"):
                if EstiloTerminalLucIA and panel_ayuda_comandos is not None:
                    panel_ayuda_comandos()
                continue
            if cmd in ("modelos", "models", "free"):
                self.listar_modelos_gratuitos()
                continue
            if cmd in ("minar", "mine"):
                blk = self.servidor_bks.minar_transacciones_pendientes()
                if blk:
                    if EstiloTerminalLucIA:
                        EstiloTerminalLucIA.renderizar_notificacion_bloque(blk.indice, blk.hash_bloque)
                    else:
                        print(f"Bloque #{blk.indice} minado: {blk.hash_bloque}")
                else:
                    print("  No hay transacciones pendientes para minar.")
                continue
            if cmd in ("api", "apikey", "registrar api"):
                try:
                    registrar_key_vault_openrouter()
                except Exception as e_api:
                    print(f"  No se pudo registrar: {e_api}")
                continue
            if cmd.startswith("modelo "):
                nuevo_mod = entrada[7:].strip()
                ok = bool(self.cliente_iafree and self.cliente_iafree.gestor.seleccionar_por_id(nuevo_mod))
                col, msg = (
                    ("\033[38;5;48m", f"Modelo gratuito seleccionado: {nuevo_mod}")
                    if ok
                    else ("\033[38;5;214m", f"Modelo '{nuevo_mod}' no encontrado en catalogo :free.")
                )
                print(f"  {col}{msg}\033[0m")
                continue
            if self._atender_revision(entrada):
                continue
            if self._atender_constructor(entrada):
                continue
            if cmd in _COMANDOS_RFPRMN:
                if not self.ejecutar_comando_rfprmn(cmd):
                    break
                continue
            try:
                from SBSTM.SistemasLC.STM_SBTM_1.comandos import despachar, es_comando
                if es_comando(entrada):
                    res_cmd = despachar(entrada)
                    if res_cmd:
                        print(f"\n{res_cmd}\n")
                    continue
            except Exception:
                pass
            self.procesar_turno_dialogo(entrada)
        self.activa = False
        if getattr(self, "chat_lc", None) is not None:
            try:
                self.chat_lc.cerrar()
            except Exception:
                pass

    def cerrar_sistema(self) -> None:
        """[ES] Cierre ordenado: minado de bloques pendientes y conservación de datos (H1).
        [EN] Graceful shutdown: mines pending blocks and preserves local data (H1).
        """
        if getattr(self, "chat_lc", None) is not None:
            try:
                self.chat_lc.cerrar()
            except Exception:
                pass
        with self.lock:
            if not self.servidor_bks:
                return
            print("\n\033[38;5;51m" + "=" * 76 + "\033[0m\n  \033[1;37mCONSOLIDANDO ESTADO COGNITIVO...\033[0m")
            try:
                blk = self.servidor_bks.minar_transacciones_pendientes()
                if blk:
                    print(f"  Bloque final consolidado: \033[38;5;220m{blk.hash_bloque[:28]}...\033[0m")
            except Exception:
                pass
            try:
                res_cierre = self.servidor_bks.cerrar_sesion_y_subir_ipfs()
                if res_cierre.get("ipfs_ok", False):
                    print("  \033[38;5;48mSincronizacion IPFS completada. Ledger y pesos subidos.\033[0m")
                else:
                    print(
                        "  \033[38;5;220m[H1] IPFS no disponible. "
                        "Ledger y PSNRL CONSERVADOS en disco (no borrados).\033[0m"
                    )
                    err = res_cierre.get("ipfs_error", "")
                    if err:
                        print(f"  \033[38;5;241m  Detalle: {err[:120]}\033[0m")
            except Exception as e_close:
                print(f"  \033[38;5;214mCierre: {e_close}\033[0m")
            print("\033[38;5;51m" + "=" * 76 + "\033[0m\n")
            self.servidor_bks = None
            res = limpiar_rutas_stmch()
            print(f"  STM_CH cache limpiada: {res.get('borrados', 0)} artefactos.")
            if getattr(self, "subsistema_neural", None):
                try:
                    self.subsistema_neural.cerrar()
                except Exception:
                    pass
            if getattr(self, "comunidad", None):
                try:
                    self.comunidad.parar_servidor()
                    print("  [COM]  Servidor Comunidad   : cerrado.")
                except Exception:
                    pass


class ContextoOrquestadorLucIA:
    """[ES] Gestor de contexto para pruebas, evaluación o invocación programática.
    [EN] Context manager for testing, evaluation, or programmatic invocation.
    """

    def __init__(self) -> None:
        self.orquestador = OrquestadorSistemaLucIA()

    def __enter__(self) -> OrquestadorSistemaLucIA:
        if not self.orquestador.inicializar_subsistemas():
            raise RuntimeError("Fallo durante la inicializacion de subsistemas en LucIA")
        return self.orquestador

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        self.orquestador.cerrar_sistema()
        return False
