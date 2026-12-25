'\nmainLCSTM.py - Orquestador Central del Sistema Cognitivo LucIA (WoldVirtualP2P3D 2026)\n=====================================================================================\nCoordinacion maestro: Blockchain BKSVCB, Sesion P2P, IAFREE ($0.00), STYLOS y RPLC.\n'

from __future__ import annotations
import ast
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
        except Exception:
            ruta_ledger = SRC_DIR / "STM_CH" / "blockchain_ledger.json"
        if ruta_ledger.is_file():
            try:
                datos = json.loads(ruta_ledger.read_text(encoding="utf-8"))
                for bloque in datos.get("cadena", []):
                    sintesis = (f"Bloque {bloque['indice']} | Hash: {bloque['hash_bloque']} "
                                f"| Merkle: {bloque['merkle_root']}")
                    vector = conversor.encoder.encode(sintesis)
                    activacion, _ = conversor._propagar_todas_las_neuronas(vector)
                    _, norma_app, _ = conversor._actualizar_pesos_en_todas_las_neuronas(
                        vector, activacion, factor=1.0)
                    norma += float(norma_app or 0.0)
                    bloques += 1
            except Exception as error:
                return {"ok": False, "motivo": f"ledger: {type(error).__name__}: {error}"}
        npz, meta = conversor.persistir_pesos_en_psnrl(etiqueta=etiqueta)
        return {
            "ok": True,
            "bloques": bloques,
            "norma_acumulada": round(norma, 5),
            "npz": str(npz),
            "json": str(meta),
            "psnrls": str(destino),
        }

    def crear_bloque(self, epocas: int = 300) -> Dict[str, Any]:
        """[ES] Ejecuta el flujo de BKLC y muestra el bloque en terminal.

        Crea ``NeuronaPrincipal`` (contexto y pesos de BKLC), entrena, guarda
        pesos y neuronas en PSNRLS, calcula la salida y escribe el informe.
        Despues dibuja el panel del bloque en la terminal.

        [EN] Runs the BKLC flow and prints the block in the terminal.
        """
        modulo = self.modulo
        neurona = modulo.NeuronaPrincipal()
        resultado = neurona.entrenar(epocas=epocas)
        # Envia a PSNRLS todos los pesos neuronales que genera el sistema.
        try:
            conversor = (obtener_conversor_pesos_blockchain()
                         if obtener_conversor_pesos_blockchain is not None else None)
        except Exception:
            conversor = None
        try:
            envio = modulo.NeuronaPrincipal.PesosNeuronalesSTMLC.enviar_todo(
                neurona=neurona, conversor=conversor)
        except Exception as error:  # noqa: BLE001 - no tumbar el arranque
            envio = {"ok": False, "motivo": f"{type(error).__name__}: {error}"}
        bc = modulo.BlockchainSTM()
        bloque = bc.cadena.bloques[0]
        lineas = [
            "CELEBRO LC - BLOQUE EN TERMINAL (FLUJO BKLC)",
            f"BKLC: {self.BKLC_RUTA}",
            f"PSNRLS: {self.PSNRLS_DIR}",
            f"Bloque genesis: #{bloque.indice} hash {bloque.hash[:24]}...",
            f"Cadena: {len(bc.cadena.bloques)} bloques | valida: {bc.validar()}",
            f"Neurona: {neurona.NOMBRE} | salida: {neurona.salida}",
            f"Perdida: {neurona.perdida_inicial} -> {neurona.perdida_final}",
            f"Dispositivo: {neurona.dispositivo} | {neurona.descripcion_dispositivo}",
            f"Pesos: {neurona.ruta_pesos}",
            f"Pesos reunidos en PSNRLS: {envio.get('total', 'n/a')}",
            f"Informe: {neurona.informe.ruta.name}",
        ]
        print(modulo.crear_panel(lineas))
        return {
            "ok": True,
            "salida": resultado.get("salida"),
            "perdida_inicial": resultado.get("perdida_inicial"),
            "perdida_final": resultado.get("perdida_final"),
            "dispositivo": resultado.get("dispositivo"),
            "ruta_pesos": str(neurona.ruta_pesos),
            "psnrls": str(self.PSNRLS_DIR),
            "envio": envio,
            "informe": str(neurona.informe.ruta),
            "bloque_genesis": bloque.hash,
            "cadena_valida": bc.validar(),
        }

    def aplicar(self, epocas: int = 300) -> Dict[str, Any]:
        """[ES] Desvia los pesos de mainLCSTM a PSNRLS y aplica el flujo BKLC.
        [EN] Diverts mainLCSTM weights to PSNRLS and applies the BKLC flow.
        """
        pesos = self.desviar_pesos()
        bloque = self.crear_bloque(epocas=epocas)
        return {"ok": bool(pesos.get("ok") and bloque.get("ok")),
                "pesos": pesos, "bloque": bloque}

    # ---------------------------------------------------- persistencia de chat
    class Chat:
        """[ES] Persistencia de conversacion de LucIA en un .md por sesion.

        Crea ``CelebroLC/Chat/LCchat_<uuid>.md`` (nombre fijo para toda la
        sesion) y registra cada turno (usuario y respuesta). LucIA lee los
        ultimos turnos con ``contexto()`` para recordar lo dicho antes y
        responder sobre eso. Al cerrar la conversacion, ``cerrar()`` borra
        ese .md (tambien registrado con ``atexit``).

        [EN] Conversation persistence for LucIA in one .md per session.
        """

        CARPETA: Final[Path] = CONTRRF_DIR / "CelebroLC" / "Chat"
        _activa: Any = None
        MAX_TURNOS_CONTEXTO: Final[int] = 40
        MAX_CARACTERES_HISTORIAL: Final[int] = 12000
        PALABRAS_VACIAS: Final[frozenset] = frozenset((
            "que", "como", "cuando", "donde", "quien", "cual", "porque", "para",
            "pero", "este", "esta", "esto", "ese", "esa", "eso", "con", "sin",
            "por", "las", "los", "una", "uno", "unos", "unas", "del", "que",
            "me", "te", "se", "mi", "tu", "su", "mis", "tus", "sus", "ya",
            "muy", "mas", "más", "fue", "era", "son", "soy", "eres", "hay",
            "has", "han", "he", "ha", "de", "la", "el", "en", "un", "al",
            "lo", "le", "si", "sí", "no", "y", "o", "a", "e", "u",
            "antes", "ahora", "dije", "dijo", "dijiste", "dime", "hola", "que",
            "recuerdas", "acuerdas", "recuerdo", "sobre", "algo"))

        def __new__(cls, carpeta: Optional[Path] = None) -> "CelebroLC.Chat":
            """Reutiliza el .md activo de la sesion si ya hay uno abierto."""
            ruta_carpeta = Path(carpeta) if carpeta is not None else cls.CARPETA
            activa = cls._activa
            if activa is not None and not activa.cerrado and activa.carpeta == ruta_carpeta:
                return activa
            return super().__new__(cls)

        def __init__(self, carpeta: Optional[Path] = None) -> None:
            if getattr(self, "_iniciado", False):
                return
            import uuid
            self.carpeta: Path = Path(carpeta) if carpeta is not None else self.CARPETA
            self.carpeta.mkdir(parents=True, exist_ok=True)
            self.uuid: str = str(uuid.uuid4())
            self.ruta: Path = self.carpeta / f"LCchat_{self.uuid}.md"
            self.turnos: int = 0
            self.cerrado: bool = False
            self.ruta.write_text(
                f"# LCchat_{self.uuid}\n\n"
                f"Persistencia de conversacion de LucIA.\n"
                f"Se borra al cerrar la conversacion.\n"
                f"LucIA repasa este archivo antes de cada respuesta.\n",
                encoding="utf-8",
            )
            self._iniciado: bool = True
            type(self)._activa = self
            atexit.register(self.cerrar)

        @classmethod
        def activo(cls) -> Optional["CelebroLC.Chat"]:
            """Devuelve el .md activo de la sesion, o None si no hay."""
            activa = cls._activa
            return activa if activa is not None and not activa.cerrado else None

        def sincronizar(self) -> str:
            """Limpia marcas de codigo y devuelve la ruta y el texto del .md."""
            self.turnos = len(self.historial())
            return self.leer_md()

        def registrar(self, usuario: str, respuesta: str) -> Path:
            """[ES] Añade un turno (usuario y respuesta) al .md de la sesion.
            [EN] Appends one turn (user and answer) to the session .md.
            """
            if self.cerrado:
                return self.ruta
            self.turnos += 1
            fecha = time.strftime("%Y-%m-%d %H:%M:%S")
            bloque = (
                f"\n## Turno {self.turnos} - {fecha}\n\n"
                f"### Usuario\n\n{str(usuario).strip()}\n\n"
                f"### LucIA\n\n{str(respuesta).strip()}\n"
            )
            try:
                with self.ruta.open("a", encoding="utf-8") as fichero:
                    fichero.write(bloque)
            except OSError:
                pass
            return self.ruta

        def leer_md(self) -> str:
            """[ES] Lee el .md de la sesion desde disco (siempre fresco).
            [EN] Reads the session .md from disk (always fresh).
            """
            try:
                return self.ruta.read_text(encoding="utf-8")
            except OSError:
                return ""

        def historial(self) -> List[Dict[str, str]]:
            """[ES] Devuelve la lista de turnos leidos del .md de la sesion.
            [EN] Returns the list of turns read from the session .md.
            """
            texto = self.leer_md()
            if not texto:
                return []
            turnos: List[Dict[str, str]] = []
            seccion = ""
            usuario: List[str] = []
            respuesta: List[str] = []
            for linea in texto.splitlines():
                if linea.startswith("## Turno "):
                    if usuario or respuesta:
                        turnos.append({"usuario": "\n".join(usuario).strip(),
                                       "respuesta": "\n".join(respuesta).strip()})
                    usuario, respuesta, seccion = [], [], ""
                elif linea.strip() == "### Usuario":
                    seccion = "usuario"
                elif linea.strip() == "### LucIA":
                    seccion = "lucia"
                elif seccion == "usuario":
                    usuario.append(linea)
                elif seccion == "lucia":
                    respuesta.append(linea)
            if usuario or respuesta:
                turnos.append({"usuario": "\n".join(usuario).strip(),
                               "respuesta": "\n".join(respuesta).strip()})
            return turnos

        def _turnos_en_presupuesto(self, limite: Optional[int] = None) -> List[Dict[str, str]]:
            """[ES] Turnos del .md que caben en el presupuesto de caracteres.
            [EN] .md turns that fit in the character budget.
            """
            maximo = self.MAX_TURNOS_CONTEXTO if limite is None else max(1, int(limite))
            turnos = self.historial()[-maximo:]
            usados: List[Dict[str, str]] = []
            total = 0
            for turno in reversed(turnos):
                peso = len(turno["usuario"]) + len(turno["respuesta"]) + 20
                if usados and total + peso > self.MAX_CARACTERES_HISTORIAL:
                    break
                usados.append(turno)
                total += peso
            usados.reverse()
            return usados

        def contexto(self, limite: Optional[int] = None) -> str:
            """[ES] Historial completo (con presupuesto) leido del .md para repasarlo.
            [EN] Full history (budgeted) read from the .md to review it.
            """
            turnos = self._turnos_en_presupuesto(limite)
            if not turnos:
                return ""
            lineas = ["[HISTORIAL DE CONVERSACION]"]
            for turno in turnos:
                lineas.append(f"Usuario: {turno['usuario']}")
                lineas.append(f"LucIA: {turno['respuesta']}")
            return "\n".join(lineas) + "\n\n"

        def prompt_coherente(self, pregunta: str) -> str:
            """[ES] Construye el prompt repasando el .md turno a turno.

            Antes de responder, ordena al modelo leer el historial guardado en
            ``LCchat_<uuid>.md`` y responder con coherencia, igual que una IA
            que recuerda toda la conversacion.

            [EN] Builds the prompt by reviewing the .md turn by turn.
            """
            turnos = self._turnos_en_presupuesto()
            if not turnos:
                return pregunta
            lineas = [
                f"[INSTRUCCION] Eres LucIA. Antes de responder, LEE Y REPASA el historial "
                f"de esta conversacion guardado en {self.ruta.name}. Usalo para responder "
                "con coherencia y continuidad, como si recordaras todo lo dicho. "
                "Si el usuario pregunta por algo que ya conto o pregunto antes, responde "
                "con ese dato exacto del historial. No digas que no recuerdas la "
                "conversacion ni pidas que te la repitan.",
                f"=== INICIO HISTORIAL ({self.ruta.name}) ===",
            ]
            for numero, turno in enumerate(turnos, start=1):
                lineas.append(f"[Turno {numero}]")
                lineas.append(f"Usuario: {turno['usuario']}")
                lineas.append(f"LucIA: {turno['respuesta']}")
            lineas.append(f"=== FIN HISTORIAL ({self.ruta.name}) ===")
            lineas.append("")
            lineas.append(f"Pregunta actual del usuario: {pregunta}")
            lineas.append("Respuesta coherente de LucIA (en primera persona, usando el historial):")
            return "\n".join(lineas) + "\n"

        def mensajes(self, pregunta: str) -> List[Dict[str, str]]:
            """[ES] Historial como mensajes usuario/asistente para APIs de chat.
            [EN] History as user/assistant messages for chat APIs.
            """
            lista: List[Dict[str, str]] = [{
                "role": "system",
                "content": (
                    "Eres LucIA, sistema cognitivo de WoldVirtualP2P3D. Repasa el "
                    "historial y responde en primera persona, con coherencia y "
                    "continuidad, usando lo que ya se dijo."
                ),
            }]
            for turno in self._turnos_en_presupuesto():
                lista.append({"role": "user", "content": turno["usuario"]})
                lista.append({"role": "assistant", "content": turno["respuesta"]})
            lista.append({"role": "user", "content": pregunta})
            return lista

        @classmethod
        def _palabras(cls, texto: str) -> set:
            import re
            palabras = re.findall(r"[a-záéíóúüñ0-9_]+", str(texto).lower())
            return {p for p in palabras if len(p) > 2 and p not in cls.PALABRAS_VACIAS}

        def recordar(self, pregunta: str, maximo: int = 3) -> List[Dict[str, str]]:
            """[ES] Busca en el .md los turnos relacionados con la pregunta.
            [EN] Finds in the .md the turns related to the question.
            """
            claves = self._palabras(pregunta)
            if not claves:
                return []
            puntuados: List[Tuple[int, int, Dict[str, str]]] = []
            for indice, turno in enumerate(self.historial()):
                texto = f"{turno['usuario']} {turno['respuesta']}"
                comunes = claves & self._palabras(texto)
                if comunes:
                    puntuados.append((len(comunes), indice, turno))
            puntuados.sort(key=lambda item: (item[0], item[1]), reverse=True)
            return [turno for _, _, turno in puntuados[:maximo]]

        def respuesta_sin_modelo(self, pregunta: str) -> str:
            """[ES] Respuesta coherente leyendo el .md cuando no hay modelo.

            Usa los turnos relacionados de la conversacion para recordar lo que
            el usuario dijo antes o lo que LucIA respondio.

            [EN] Coherent answer reading the .md when no model is available.
            """
            turnos = self.historial()
            if not turnos:
                return ("Todavia no hemos hablado de eso en esta conversacion. "
                        "Cuentame y lo tendre en cuenta.")
            relacionados = self.recordar(pregunta)
            if relacionados:
                partes = ["Si, lo recuerdo. Esto es lo que hablamos antes:"]
                for turno in relacionados:
                    partes.append(f"- Tu me dijiste: «{turno['usuario']}»")
                    partes.append(f"  Y yo te respondi: «{turno['respuesta']}»")
                return "\n".join(partes)
            ultimo = turnos[-1]
            minuscula = str(pregunta).lower()
            if any(clave in minuscula for clave in (
                    "recuerdas", "acuerdas", "recuerdo", "antes", "dije", "dijiste")):
                return ("Si, lo recuerdo. Lo ultimo que hablamos fue: "
                        f"tu me dijiste «{ultimo['usuario']}» y yo te respondi "
                        f"«{ultimo['respuesta']}».")
            return ("Lo ultimo que hablamos fue: tu me dijiste "
                    f"«{ultimo['usuario']}» y yo te respondi «{ultimo['respuesta']}». "
                    f"Sobre «{pregunta.strip()}»: dime mas y lo relaciono con lo anterior.")

        def responder(self, pregunta: str) -> Tuple[str, str]:
            """[ES] Responde repasando el .md: modelo (IALOCAL/IAFREE) o memoria.

            Devuelve ``(respuesta, modelo_usado)`` y registra el turno en el .md.

            [EN] Answers by reviewing the .md: model (IALOCAL/IAFREE) or memory.
            """
            prompt = self.prompt_coherente(pregunta)
            respuesta, modelo = "", ""
            if get_gestor_ialocal is not None:
                try:
                    contexto_net = {"tono_cognitivo": "analitico",
                                    "estado_emocional": 0.0,
                                    "sesion_id": self.uuid}
                    respuesta, modelo = get_gestor_ialocal().ciclo(
                        prompt, contexto_net, None, None)
                except Exception:
                    respuesta, modelo = "", ""
            if not respuesta and get_cliente_iafree is not None:
                try:
                    cliente = get_cliente_iafree()
                    if cliente is not None and cliente.esta_autenticado():
                        texto, mod_id, _ = cliente.generar_respuesta(
                            prompt=prompt,
                            contexto_neuronal={"sesion_id": self.uuid},
                            stream_en_vivo=False,
                        )
                        if texto and not texto.startswith("[IAFREE]"):
                            respuesta, modelo = texto, mod_id
                except Exception:
                    respuesta, modelo = "", ""
            if not respuesta:
                respuesta, modelo = self.respuesta_sin_modelo(pregunta), "Chat-Memoria-MD"
            self.registrar(pregunta, respuesta)
            return respuesta, modelo

        def cerrar(self) -> bool:
            """[ES] Borra el .md de la conversacion al cerrar. True si lo borro.
            [EN] Deletes the conversation .md on close. True if it deleted it.
            """
            if self.cerrado:
                return False
            self.cerrado = True
            if type(self)._activa is self:
                type(self)._activa = None
            try:
                if self.ruta.exists():
                    self.ruta.unlink()
                    return True
            except OSError:
                pass
            return False

    def crear_chat(self) -> "CelebroLC.Chat":
        """[ES] Crea la persistencia de chat de esta sesion en ``CelebroLC/Chat``.
        [EN] Creates this session's chat persistence in ``CelebroLC/Chat``.
        """
        return self.Chat()


class EntornoYContextoLucIA:
    """[ES] Contenedor con clases anidadas para gestión de entorno y contexto de LucIA.
    [EN] Container with nested classes for LucIA environment and context management.
    """

    class GestorEntornoSeguro(_GestorEntornoSeguro):
        """[ES] Gestión aislada de credenciales y variables ``.env``.
        [EN] Isolated management of credentials and ``.env`` variables.
        """

    class ContextoOrquestadorLucIA(_ContextoOrquestadorLucIA):
        """[ES] Gestor de contexto (``with``) para el orquestador de LucIA.
        [EN] Context manager (``with``) for the LucIA orchestrator.
        """


GestorEntornoSeguro = EntornoYContextoLucIA.GestorEntornoSeguro
ContextoOrquestadorLucIA = EntornoYContextoLucIA.ContextoOrquestadorLucIA


from STMMDL.MDstm3 import (
    LucIAComandos as _LucIAComandos,
    LucIAIPFS as _LucIAIPFS,
    LucIAPlanificador as _LucIAPlanificador,
    LucIAServidor3D as _LucIAServidor3D,
)


class LucIAConstructor:
    """Ejecuta el constructor automático LC_constructor desde LucIA.

    Detecta peticiones de construcción en lenguaje natural y llama al módulo
    con sus valores predeterminados. Es opcional: si no importa, ``disponible``
    es False y LucIA sigue conversando.

    Es la base del futuro auto-refactor de LucIA: hoy crea jerarquías vacías;
    mañana podrá generar y refactorizar sus propios módulos.
    """

    class LucIAComandos(_LucIAComandos):
        """[ES] Máquina de comandos autónomos (RFPRMN) anidada en ``LucIAConstructor``."""

    class LucIAPlanificador(_LucIAPlanificador):
        """[ES] Planificador con señal neuronal y presupuesto de tiempo."""

    class LucIAIPFS(_LucIAIPFS):
        """[ES] Gestor de publicación y recuperación de pesos en IPFS."""

    class LucIAServidor3D(_LucIAServidor3D):
        """[ES] Puente TCP/NDJSON hacia el servidor 3D de Godot."""

    VERBOS: Final[Tuple[str, ...]] = (
        "crear", "crea", "construir", "construye", "preparar", "prepara",
        "generar", "genera", "montar", "monta", "hacer", "haz", "hazme",
    )
    CLAVES: Final[Tuple[Tuple[str, Tuple[str, ...]], ...]] = (
        ("crear todo", ("todo", "las tres", "secuencia", "proyecto completo")),
        ("crear mtbgt", ("mtbgt", "godot")),
        ("crear red neuronal", ("red neuronal", "redneuronal", "red")),
        ("crear carpeta", ("carpeta", "src", "estructura")),
    )

    def __init__(self) -> None:
        self._modulo = importar_constructor() if importar_constructor else None
        self._error = ("" if self._modulo is not None
                       else "LC_constructor no disponible")
        self._preparado = False
        self._total = 0

    @property
    def disponible(self) -> bool:
        """True si el módulo constructor se pudo cargar."""
        return self._modulo is not None

    def capacidades(self) -> str:
        """Texto para el prompt del sistema con lo que puede construir."""
        if not self.disponible:
            return ""
        return (
            "También tienes el constructor automático de LucIA y puedes usarlo:\n"
            "- `crear carpeta`: LCtrabajando/src con sus 14 subcarpetas;\n"
            "- `crear red neuronal`: LC_STM/RedNeuronal con sus 6 familias;\n"
            "- `crear mtbgt`: MTBGT con .godot, addons, AreaDeTrabajo, gdscrip, "
            "gdshader, scene y project.godot vacío;\n"
            "- `crear todo`: ejecuta las tres en orden.\n"
            "LC_constructor está EN CONSTRUCCIÓN y ya operativo para crear "
            "estructura; es la base de tu auto-refactor. Reconoce esta capacidad "
            "y no la niegues. Al arrancar ejecutas `crear todo` automáticamente, "
            "sin esperar a que te lo pidan. Cuando te pidan crear esas "
            "jerarquías, ejecuta el comando; no digas que no puedes."
        )

    def detectar(self, texto: str) -> Optional[str]:
        """Acción de construcción pedida en la frase, o None."""
        minuscula = texto.lower()
        if any(neg in minuscula for neg in (
                "no crear", "no crees", "no quiero crear", "cancelar")):
            return None
        if not any(verbo in minuscula for verbo in self.VERBOS):
            return None
        for accion, claves in self.CLAVES:
            if any(clave in minuscula for clave in claves):
                return accion
        return None

    def _jerarquias_presentes(self) -> bool:
        """True si las tres jerarquías del constructor ya existen."""
        if not self.disponible or self._modulo is None:
            return False
        modulo = self._modulo
        try:
            return bool(
                (Path(modulo.RUTA_PREDETERMINADA)
                 / modulo.NOMBRE_PREDETERMINADO).is_dir()
                and (Path(modulo.RUTA_RED_PREDETERMINADA)
                     / modulo.NOMBRE_RED_PREDETERMINADO).is_dir()
                and Path(modulo.RUTA_MTBGT_PREDETERMINADA).is_dir())
        except Exception:  # noqa: BLE001 - comprobación defensiva
            return False

    def _ejecutar(self, accion: str) -> Dict[str, Any]:
        """Ejecuta una acción del constructor con sus valores por defecto."""
        if self._preparado and self._jerarquias_presentes():
            return {
                "ok": True,
                "accion": accion,
                "ruta": "LCtrabajando",
                "utilidad": 1.0,
                "motivo": "jerarquías ya preparadas",
                "texto": ("LC_constructor: las jerarquías de LucIA ya están "
                          "preparadas (src, RedNeuronal, MTBGT)."),
                "resultado": {"ok": True, "total": self._total,
                              "comando": accion},
            }
        if not self.disponible or self._modulo is None:
            return {"ok": False, "accion": accion, "motivo": self._error}
        try:
            resultado = self._modulo.ejecutar_orden(accion)
            texto_resultado = self._modulo.formatear_resultado(resultado)
        except Exception as error:  # noqa: BLE001 - no tumbar el chat
            return {"ok": False, "accion": accion,
                    "motivo": f"{type(error).__name__}: {error}"}
        ruta = (resultado.get("ruta_mtbgt") or resultado.get("ruta")
                or "LCtrabajando")
        return {
            "ok": bool(resultado.get("ok")),
            "accion": accion,
            "ruta": str(ruta),
            "utilidad": 1.0,
            "motivo": ("jerarquía creada correctamente"
                       if resultado.get("ok")
                       else str(resultado.get("error", "sin detalle"))),
            "texto": texto_resultado,
            "resultado": resultado,
        }

    def atender(self, texto: str) -> Optional[Dict[str, Any]]:
        """Ejecuta la construcción detectada y devuelve el resultado."""
        accion = self.detectar(texto)
        if accion is None:
            return None
        return self._ejecutar(accion)

    def construir_base(self) -> Dict[str, Any]:
        """Crea solo la primera jerarquía (``src``) al arrancar."""
        resultado = self._ejecutar("crear carpeta")
        if resultado.get("ok"):
            self._preparado = True
            self._total = int((resultado.get("resultado") or {}).get("total", 0))
        return resultado

    def construir_todo(self) -> Dict[str, Any]:
        """Ejecuta ``crear todo`` una vez y recuerda que quedó preparado."""
        resultado = self._ejecutar("crear todo")
        if resultado.get("ok"):
            self._preparado = True
            self._total = int((resultado.get("resultado") or {}).get("total", 0))
        return resultado


from STMMDL.MDstm4 import (
    LucIAPuenteComandos as _LucIAPuenteComandos,
    SistemaPuenteYArranque as _SistemaPuenteYArranque,
    main as _md4_main,
    obtener_diagnostico_orquestador as _obtener_diagnostico_orquestador,
)


class ModuloPuenteYArranque(_SistemaPuenteYArranque):
    """[ES] Clase contenedora activa en ``mainLCSTM.py`` para ``STMMDL.MDstm4``.
    Agrupa ``LucIAPuenteComandos`` como clase anidada junto con ``diagnostico()``
    y ``ejecutar()`` (``main()``).
    """

    class LucIAPuenteComandos(_LucIAPuenteComandos):
        """[ES] Puente conversacional RFPRMN anidado en ``ModuloPuenteYArranque``."""


LucIAPuenteComandos = ModuloPuenteYArranque.LucIAPuenteComandos
obtener_diagnostico_orquestador = _obtener_diagnostico_orquestador
main = _md4_main


class RevisorLC:
    """[ES] Analiza un directorio indicado por el usuario con el comando
    ``revision LC <directorio>``.

    Recorre la carpeta (sin entrar en carpetas de cache o control de
    versiones), cuenta carpetas, archivos, bytes y lineas, agrupa por
    extension, detecta archivos vacios y binarios, comprueba la sintaxis de
    los archivos Python y lista los archivos mas grandes. Devuelve un diccionario
    con los datos y el texto del informe para terminal.

    [EN] Reviews a user-provided directory through the command
    ``revision LC <directory>`` and returns the data plus a terminal report.
    """

    COMANDO: Final[str] = "revision lc"
    CARPETAS_IGNORADAS: Final[frozenset] = frozenset((
        ".git", "__pycache__", ".dev", "node_modules", ".venv", "venv",
        ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode",
    ))
    MAX_GRANDES: Final[int] = 10
    MAX_ERRORES_SINTAXIS: Final[int] = 20

    @classmethod
    def es_comando(cls, texto: str) -> bool:
        """True si el texto es el comando ``revision LC`` (con o sin directorio)."""
        limpio = str(texto or "").strip().lower()
        return limpio == cls.COMANDO or limpio.startswith(cls.COMANDO + " ")

    @classmethod
    def directorio_en(cls, texto: str) -> str:
        """Devuelve el directorio adjunto al comando, o cadena vacia."""
        original = str(texto or "").strip()
        if not cls.es_comando(original):
            return ""
        return original[len(cls.COMANDO):].strip().strip("\"'")

    @staticmethod
    def _resolver(directorio: str) -> Path:
        ruta = Path(directorio).expanduser()
        if not ruta.is_absolute():
            candidato = Path.cwd() / ruta
            ruta = candidato if candidato.exists() else CONTRRF_DIR / ruta
        return ruta

    @staticmethod
    def _leer_lineas(ruta: Path) -> Optional[int]:
        """Cuenta lineas de un archivo; None si parece binario o no se lee."""
        try:
            datos = ruta.read_bytes()
        except OSError:
            return None
        if b"\x00" in datos[:8192]:
            return None
        return len(datos.decode("utf-8", errors="replace").splitlines())

    @staticmethod
    def _error_sintaxis(ruta: Path) -> str:
        """Devuelve el error de sintaxis Python, o cadena vacia si es valido."""
        try:
            fuente = ruta.read_text(encoding="utf-8", errors="replace")
            ast.parse(fuente, filename=str(ruta))
        except SyntaxError as error:
            return f"linea {error.lineno or 0}: {error.msg}"
        except (OSError, ValueError):
            return ""
        return ""

    def analizar(self, directorio: str) -> Dict[str, Any]:
        """[ES] Recorre y analiza el directorio; devuelve datos y informe de texto."""
        ruta = self._resolver(directorio)
        if not ruta.exists():
            return {
                "ok": False,
                "directorio": str(ruta),
                "motivo": "directorio no encontrado",
                "texto": f"  [Revision LC] Directorio no encontrado: {ruta}",
            }
        if not ruta.is_dir():
            return {
                "ok": False,
                "directorio": str(ruta),
                "motivo": "la ruta no es un directorio",
                "texto": f"  [Revision LC] La ruta no es un directorio: {ruta}",
            }
        carpetas = 0
        archivos = 0
        total_bytes = 0
        total_lineas = 0
        vacios = 0
        binarios = 0
        errores_lectura = 0
        por_extension: Dict[str, Dict[str, int]] = {}
        grandes: List[Tuple[int, str, int]] = []
        errores_sintaxis: List[Dict[str, str]] = []
        for raiz, dirs, nombres in os.walk(ruta):
            dirs[:] = [d for d in dirs if d not in self.CARPETAS_IGNORADAS]
            carpetas += len(dirs)
            for nombre in nombres:
                archivo = Path(raiz) / nombre
                try:
                    tam = archivo.stat().st_size
                except OSError:
                    errores_lectura += 1
                    continue
                archivos += 1
                total_bytes += tam
                extension = archivo.suffix.lower() or "(sin extension)"
                datos = por_extension.setdefault(
                    extension, {"archivos": 0, "lineas": 0, "bytes": 0})
                datos["archivos"] += 1
                datos["bytes"] += tam
                if tam == 0:
                    vacios += 1
                    continue
                lineas = self._leer_lineas(archivo)
                if lineas is None:
                    binarios += 1
                    continue
                datos["lineas"] += lineas
                total_lineas += lineas
                grandes.append((tam, str(archivo.relative_to(ruta)), lineas))
                if extension == ".py" and len(errores_sintaxis) < self.MAX_ERRORES_SINTAXIS:
                    error = self._error_sintaxis(archivo)
                    if error:
                        errores_sintaxis.append(
                            {"archivo": str(archivo.relative_to(ruta)), "error": error})
        grandes.sort(key=lambda item: item[0], reverse=True)
        grandes = grandes[: self.MAX_GRANDES]
        lineas_texto = [
            "REVISION LC - INFORME DE DIRECTORIO",
            f"Directorio: {ruta}",
            f"Carpetas: {carpetas} | Archivos: {archivos} | Bytes: {total_bytes} | Lineas: {total_lineas}",
            f"Vacios: {vacios} | Binarios: {binarios} | Sin leer: {errores_lectura}",
            "Por extension:",
        ]
        for extension, datos in sorted(
                por_extension.items(), key=lambda item: (-item[1]["archivos"], item[0])):
            lineas_texto.append(
                f"  {extension:<16} archivos={datos['archivos']:<5} "
                f"lineas={datos['lineas']:<8} bytes={datos['bytes']}")
        lineas_texto.append("Archivos mas grandes:")
        for tam, relativo, lineas in grandes:
            lineas_texto.append(f"  {tam:>10} bytes | {lineas:>7} lineas | {relativo}")
        if errores_sintaxis:
            lineas_texto.append("Errores de sintaxis Python:")
            for item in errores_sintaxis:
                lineas_texto.append(f"  {item['archivo']} -> {item['error']}")
        return {
            "ok": True,
            "directorio": str(ruta),
            "carpetas": carpetas,
            "archivos": archivos,
            "bytes": total_bytes,
            "lineas": total_lineas,
            "vacios": vacios,
            "binarios": binarios,
            "sin_leer": errores_lectura,
            "por_extension": por_extension,
            "grandes": grandes,
            "errores_sintaxis": errores_sintaxis,
            "texto": "\n".join(lineas_texto),
        }

    def atender(self, texto: str) -> Optional[Dict[str, Any]]:
        """[ES] Atiende el comando ``revision LC``; None si el texto no es el comando."""
        if not self.es_comando(texto):
            return None
        directorio = self.directorio_en(texto)
        if not directorio:
            return {
                "ok": False,
                "motivo": "falta el directorio",
                "texto": "  Uso: revision LC <directorio>",
            }
        return self.analizar(directorio)


from STMMDL.MDstm2 import configurar_dependencias as _configurar_deps_md2

_configurar_deps_md2(**globals())

_md4_main_original = main


def main() -> int:
    """[ES] Arranca el flujo BKLC (bloque en terminal y desvio de pesos a PSNRLS)
    y despues inicia el orquestador de mainLCSTM.
    [EN] Starts the BKLC flow (terminal block and weight diversion to PSNRLS)
    and then starts the mainLCSTM orchestrator.
    """
    try:
        CelebroLC().aplicar()
    except Exception as error:  # noqa: BLE001 - no tumbar el arranque
        print(f"  [BKLC] CelebroLC           : AVISO ({type(error).__name__}: {error})")
    return _md4_main_original()


if __name__ == "__main__":
    sys.exit(main())