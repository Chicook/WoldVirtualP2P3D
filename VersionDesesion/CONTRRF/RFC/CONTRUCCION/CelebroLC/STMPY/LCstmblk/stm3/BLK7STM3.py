"""
BLK7STM3 - Autodiagnostico e introspeccion de LucIA.

Revisa blockchain, red neuronal, modelos de IA, RAM, integridad de archivos,
errores runtime y subsistemas extra. Devuelve datos o un informe de texto.
Usa una sola configuracion de ctypes y lee archivos por lineas, con menos
memoria que el modulo original. Se puede importar sin ejecutar nada.

Uso: python stm3/BLK7STM3.py
"""

# Los subsistemas SBSTM viven en TLLDCD/src y se resuelven en ejecucion.
# pyright: reportMissingImports=false

from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, Final, List, Optional

_STMPY_DIR: Final[Path] = Path(__file__).resolve().parent.parent
SRC_DIR: Final[Path] = next(
    (c for c in (
        _STMPY_DIR.parents[1] / "TLLDCD" / "src",
        _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
    ) if c.is_dir()),
    _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
)
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

_URL_OLLAMA: Final[str] = "http://localhost:11434/api/tags"
_LIMITE_RAM_MB: Final[int] = 150
_LIMITE_ARCHIVO: Final[int] = 450

__all__: Final[List[str]] = [
    "AutodiagnosticoLucIA", "ejecutar_diagnostico",
    "obtener_datos_diagnostico", "es_peticion_diagnostico",
    "es_peticion_autoconocimiento", "respuesta_autodiagnostico_lucia",
]


class _MemInfo(ctypes.Structure):
    """Struct Win64 de PROCESS_MEMORY_COUNTERS."""

    _fields_ = [
        ("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


_GPM: Any = None
_GCP: Any = None
_RAM_CONFIGURADA = False

def _funciones_ram() -> Optional[tuple[Any, Any]]:
    """Configura las funciones Win32 una sola vez y las reutiliza."""
    global _GPM, _GCP, _RAM_CONFIGURADA
    if _RAM_CONFIGURADA:
        return (_GPM, _GCP) if _GPM is not None and _GCP is not None else None
    _RAM_CONFIGURADA = True
    try:
        windll = getattr(ctypes, "windll", None)
        if windll is None:
            return None
        _GPM = windll.psapi.GetProcessMemoryInfo
        _GPM.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        _GPM.restype = ctypes.c_int
        _GCP = windll.kernel32.GetCurrentProcess
        _GCP.argtypes = []
        _GCP.restype = ctypes.c_void_p
    except Exception:
        _GPM = _GCP = None
        return None
    return _GPM, _GCP

def _ram_proceso_mb() -> float:
    """RAM real del proceso via GetProcessMemoryInfo; -1.0 si no se puede medir."""
    funciones = _funciones_ram()
    if funciones is None:
        return -1.0
    gpm, gcp = funciones
    try:
        mi = _MemInfo()
        mi.cb = ctypes.sizeof(mi)
        if not gpm(gcp(), ctypes.byref(mi), mi.cb) or mi.WorkingSetSize == 0:
            return -1.0
        return round(mi.WorkingSetSize / (1024 * 1024), 2)
    except Exception:
        return -1.0


# ================================================================== clase principal
class AutodiagnosticoLucIA:
    """Motor de inspeccion introspectiva del sistema LucIA."""

    def __init__(self, src_dir: Optional[Path] = None) -> None:
        self.src_dir = Path(src_dir) if src_dir is not None else SRC_DIR

    # -------------------------------------------------------------- subsistemas
    def inspeccionar_blockchain(self) -> Dict[str, Any]:
        """Evalua el estado del servidor blockchain BKSVCB y su ledger."""
        try:
            from STM_BKCH.stm_bkch1.BKSVCB import CelebroBlockchain

            bks = CelebroBlockchain()
            valida, err = bks.validar_cadena()
            return {
                "estado": "OPERATIVO" if valida else "ERROR",
                "bloques": len(bks.cadena),
                "valida": valida,
                "error": err,
                "txs_pendientes": len(bks.transacciones_pendientes),
            }
        except Exception as exc:
            return {"estado": "FALLO", "error": str(exc)[:120]}

    def inspeccionar_red_neuronal(self) -> Dict[str, Any]:
        """Evalua las 50 neuronas, sus pesos y el transductor sinaptico."""
        try:
            from STM_BKCH.stm_bkch1.compat_local import get_conversor_pesos

            conv = get_conversor_pesos()
            neuronas = conv.neuronas
            total_n = len(neuronas)
            test_resp = conv.procesar_consulta_a_pesos("autodiagnostico sinaptico")

            # Distribucion por capa (5 capas x 10): confirma que las 50 estan en sesion.
            capas: Dict[str, int] = {}
            pesos_nulos = 0
            for neurona in neuronas:
                nid = str(neurona.get("id", "?"))
                capa = "".join(c for c in nid if not c.isdigit())
                capas[capa] = capas.get(capa, 0) + 1
                if not neurona.get("peso"):
                    pesos_nulos += 1

            return {
                "estado": "OPERATIVO" if total_n >= 50 else "DEGRADADO",
                "total_neuronas": total_n,
                "distribucion_capas": capas,
                "pesos_sin_actualizar": pesos_nulos,
                "pasos_sesion": getattr(conv, "pasos_sesion", -1),
                "deriva_acumulada": round(float(conv.deriva_acumulada), 6),
                "tono_inferido": test_resp.get("tono_cognitivo", "desconocido"),
                "valencia_inferida": test_resp.get("estado_emocional", 0.0),
            }
        except Exception as exc:
            return {"estado": "FALLO", "error": str(exc)[:120]}

    def inspeccionar_modelos_ia(self) -> Dict[str, Any]:
        """Detecta Ollama local y el cliente OpenRouter :free."""
        resultado: Dict[str, Any] = {
            "ollama_activo": False,
            "modelos_locales": [],
            "openrouter_activo": False,
            "modelos_free_total": 0,
        }
        try:
            peticion = urllib.request.Request(_URL_OLLAMA)
            with urllib.request.urlopen(peticion, timeout=1.5) as resp:
                datos = json.loads(resp.read().decode("utf-8"))
            # dict.fromkeys quita repetidos y conserva el orden.
            nombres = (m.get("name", "") for m in datos.get("models", []))
            resultado["modelos_locales"] = list(dict.fromkeys(n for n in nombres if n))
            resultado["ollama_activo"] = True
        except Exception:
            pass

        try:
            from SBSTM.SistemasLC.STM_SBTM_1.IAFREE import get_cliente_iafree

            cliente = get_cliente_iafree()
            resultado["openrouter_activo"] = bool(cliente.esta_autenticado())
            resultado["modelos_free_total"] = len(cliente.gestor.listar_modelos())
        except Exception:
            pass
        return resultado

    # -------------------------------------------------------------- recursos
    def inspeccionar_presion_memoria(self) -> Dict[str, Any]:
        """Mide la huella RAM actual del proceso Python en MB."""
        mb = _ram_proceso_mb()
        if 0 <= mb < _LIMITE_RAM_MB:
            estado = "OPTIMO"
        elif mb < 300:
            estado = "ADVERTENCIA"
        else:
            estado = "CRITICO"
        return {"ram_mb": mb, "estado": estado, "limite_mb": _LIMITE_RAM_MB}

    def inspeccionar_integridad_archivos(self, max_lineas: int = _LIMITE_ARCHIVO) -> Dict[str, Any]:
        """Verifica que ningun archivo .py de src/ exceda el limite de lineas."""
        archivos_excedidos: List[Dict[str, Any]] = []
        total_py = 0
        for py_path in self.src_dir.rglob("*.py"):
            total_py += 1
            try:
                with py_path.open("r", encoding="utf-8", errors="replace") as fh:
                    lineas = sum(1 for _ in fh)
                if lineas > max_lineas:
                    archivos_excedidos.append({
                        "archivo": str(py_path.relative_to(self.src_dir)),
                        "lineas": lineas,
                    })
            except Exception:
                pass
        return {
            "total_archivos_py": total_py,
            "archivos_excedidos": archivos_excedidos,
            "limite_respetado": not archivos_excedidos,
        }

    def inspeccionar_errores_recientes(self) -> Dict[str, Any]:
        """Consulta el GestorErroresSistema centralizado."""
        try:
            from SBSTM.SistemasLC.STM_SBTM_1.gestor_errores import obtener_gestor_errores

            resumen = obtener_gestor_errores().resumen_errores()
            return {
                "total_errores_registrados": resumen.get("total", 0),
                "ultimos": resumen.get("errores", [])[-5:],
            }
        except Exception:
            return {"total_errores_registrados": 0, "ultimos": []}

    def inspeccionar_subsistemas_extra(self) -> Dict[str, Any]:
        """IPFS, voz, RAG, memoria de sesion, watchdog y vault."""
        extra: Dict[str, Any] = {}
        try:
            from STMIPFS.SBSTMPYIPFS import ipfs_launcher  # noqa: F401

            extra["ipfs"] = "MODULO_OK"
        except Exception as exc:
            extra["ipfs"] = f"NO_DISPONIBLE ({str(exc)[:60]})"

        try:
            from SBSTM.SistemasLC.STM_SBTM_3 import voice_engine  # noqa: F401

            extra["voz"] = "DISPONIBLE"
        except Exception:
            extra["voz"] = "NO_DISPONIBLE"

        try:
            from STM_IA.STM_Informacion import conocimiento

            cdir = getattr(conocimiento, "CONOCIMIENTO_DIR", None)
            extra["rag_docs"] = len(list(cdir.glob("*"))) if cdir else -1
        except Exception:
            extra["rag_docs"] = -1

        try:
            from STM_CH.STM_herramientas.rutas import PSNRL_DIR

            extra["memorias_sesion"] = len(list(Path(PSNRL_DIR).glob("memoria_*.json")))
        except Exception:
            extra["memorias_sesion"] = -1

        try:
            extra["watchdog_vivo"] = any(
                t.name.startswith("Watchdog") or "watchdog" in t.name.lower()
                for t in threading.enumerate()
            )
        except Exception:
            extra["watchdog_vivo"] = False

        try:
            from STM_SGR.STM_CNX.vault_openrouter import obtener_key

            extra["vault_key"] = bool(obtener_key())
        except Exception:
            extra["vault_key"] = bool(os.getenv("OPENROUTER_API_KEY"))
        return extra

    # -------------------------------------------------------------- informe
    @staticmethod
    def _evaluar_salud(datos: Dict[str, Any]) -> bool:
        """Aplica los mismos criterios de salud que el modulo original."""
        ia = datos["modelos_ia"]
        return bool(
            datos["blockchain"].get("estado") == "OPERATIVO"
            and datos["red_neuronal"].get("estado") == "OPERATIVO"
            and datos["integridad_codigo"].get("limite_respetado") is True
            and datos["errores_runtime"].get("total_errores_registrados", 0) == 0
            and datos["presion_memoria"].get("estado") in ("OPTIMO", "ADVERTENCIA")
            and (ia.get("ollama_activo") or ia.get("openrouter_activo"))
        )

    def ejecutar_diagnostico_completo(self) -> Dict[str, Any]:
        """Ejecuta todas las inspecciones y devuelve el reporte consolidado."""
        t0 = time.perf_counter()
        datos: Dict[str, Any] = {
            "blockchain": self.inspeccionar_blockchain(),
            "red_neuronal": self.inspeccionar_red_neuronal(),
            "modelos_ia": self.inspeccionar_modelos_ia(),
            "integridad_codigo": self.inspeccionar_integridad_archivos(),
            "errores_runtime": self.inspeccionar_errores_recientes(),
            "presion_memoria": self.inspeccionar_presion_memoria(),
            "subsistemas_extra": self.inspeccionar_subsistemas_extra(),
        }
        datos["version"] = "2026.6.1"
        datos["timestamp"] = time.time()
        datos["duracion_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        datos["salud_general"] = "OPTIMO" if self._evaluar_salud(datos) else "DEGRADADO"
        return datos

    def generar_resumen_texto(self) -> str:
        """Genera el informe tecnico del diagnostico para terminal o LLM."""
        diag = self.ejecutar_diagnostico_completo()
        ia = diag["modelos_ia"]
        modelos = ", ".join(ia["modelos_locales"]) or "ninguno"
        lineas = [
            "=== REPORTE DE AUTODIAGNÓSTICO PROFUNDO DEL SISTEMA LUCIA ===",
            f"Salud General: {diag['salud_general']} (Tiempo de análisis: {diag['duracion_ms']} ms)",
            "",
            "1. BLOCKCHAIN (STM_BKCH):",
            f"   • Estado: {diag['blockchain'].get('estado')}",
            f"   • Bloques registrados: {diag['blockchain'].get('bloques')}",
            f"   • Criptografía SHA-256: {'VÁLIDA' if diag['blockchain'].get('valida') else 'INVÁLIDA'}",
            f"   • Transacciones pendientes: {diag['blockchain'].get('txs_pendientes', 0)}",
            "",
            "2. RED NEURONAL Y SINAPSIS (50 Neuronas):",
            f"   • Estado: {diag['red_neuronal'].get('estado')}",
            f"   • Neuronas activas: {diag['red_neuronal'].get('total_neuronas')}",
            f"   • Distribución por capa: {diag['red_neuronal'].get('distribucion_capas')}",
            f"   • Pesos sin actualizar: {diag['red_neuronal'].get('pesos_sin_actualizar')}"
            f" | Pasos sesión: {diag['red_neuronal'].get('pasos_sesion')}",
            f"   • Derivada sináptica Muon: {diag['red_neuronal'].get('deriva_acumulada')}",
            f"   • Tono cognitivo inferido: {diag['red_neuronal'].get('tono_inferido')}",
            "",
        ]
        try:
            from SBSTM.SistemasLC.STM_SBTM_2.self_context import obtener_telemetria_aprendizaje

            ap = obtener_telemetria_aprendizaje()
            if ap.get("activo"):
                lineas.extend([
                    f"   • Aprendizaje continuo en runtime: ACTIVO"
                    f" ({ap['pasos_totales']} pasos, {ap['total_snapshots']} snapshots)",
                    f"   • Telemetría Muon/Q-Learning: deriva={ap['deriva_muon']:.6f}"
                    f" | delta_q={ap['delta_q']:.5f} | eps={ap['epsilon_q']}",
                    f"   • Arquitectura evolutiva: {ap.get('fases_evolutivas', '4 Fases')}",
                ])
        except Exception:
            pass

        lineas.extend([
            "3. SUBSISTEMAS DE IA:",
            f"   • Ollama Local: {'ACTIVO' if ia['ollama_activo'] else 'INACTIVO'}",
            f"   • Modelos locales detectados: {modelos}",
            f"   • OpenRouter :free: {'CONECTADO' if ia['openrouter_activo'] else 'DESCONECTADO'}",
            f"   • Modelos remotos disponibles: {ia['modelos_free_total']}",
            "",
            "4. INTEGRIDAD ESTRUCTURAL DEL CÓDIGO:",
            f"   • Archivos analizados: {diag['integridad_codigo']['total_archivos_py']}",
            f"   • Archivos > 450 líneas: {len(diag['integridad_codigo']['archivos_excedidos'])}",
        ])
        for excedido in diag["integridad_codigo"]["archivos_excedidos"]:
            lineas.append(f"     - {excedido['archivo']} ({excedido['lineas']} líneas)")

        lineas.extend([
            "",
            "5. REGISTRO DE ERRORES RUNTIME:",
            f"   • Errores capturados: {diag['errores_runtime']['total_errores_registrados']}",
        ])
        for err in diag["errores_runtime"]["ultimos"]:
            lineas.append(f"     - [{err.get('tipo')}] {err.get('contexto')}: {err.get('mensaje')}")

        mem = diag["presion_memoria"]
        ram_val = mem.get("ram_mb", -1.0)
        ram_str = f"{ram_val} MB" if ram_val >= 0 else "no disponible"
        lineas.extend([
            "",
            "6. TELEMETRÍA DE RECURSOS (Fase 6):",
            f"   • RAM proceso: {ram_str} (umbral advertencia: {mem.get('limite_mb', 150)} MB)",
            f"   • Estado de presión: {mem.get('estado', 'desconocido')}",
        ])

        ext = diag["subsistemas_extra"]
        lineas.extend([
            "",
            "7. SUBSISTEMAS EXTRA:",
            f"   • IPFS: {ext.get('ipfs', '?')}",
            f"   • Voz neuronal: {ext.get('voz', '?')}",
            f"   • Docs RAG conocimiento: {ext.get('rag_docs', '?')}",
            f"   • Memorias de sesión: {ext.get('memorias_sesion', '?')}",
            f"   • Watchdog vivo: {ext.get('watchdog_vivo', '?')}",
            f"   • Vault OpenRouter (key presente): {ext.get('vault_key', '?')}",
            "   • Nota: blockchain/red se inspeccionan sobre estado persistido en disco,",
            "     no sobre la instancia viva del orquestador.",
        ])
        return "\n".join(lineas)


# ================================================================== API de modulo
def ejecutar_diagnostico() -> str:
    """Punto de acceso rapido: diagnostico completo como texto."""
    return AutodiagnosticoLucIA().generar_resumen_texto()

def obtener_datos_diagnostico() -> Dict[str, Any]:
    """Punto de acceso con datos estructurados para paneles STYLOS."""
    return AutodiagnosticoLucIA().ejecutar_diagnostico_completo()

def es_peticion_diagnostico(prompt: str) -> bool:
    """Detecta si la consulta pide introspeccion o autodiagnostico."""
    p = (prompt or "").lower()
    claves = [
        "diagnostico", "diagnóstico", "autodiagnostico", "autodiagnóstico",
        "que funciona y que no", "qué funciona y qué no", "estado del sistema", "salud del sistema",
        "como estas internamente", "cómo estás internamente", "revisa tu sistema", "analiza tu sistema",
        "inspecciona tu sistema", "analizarte", "analizate", "examinarte",
        "examinate", "analisis de ti", "análisis de ti", "chequea tus subsistemas",
        "revisate", "revísate", "evaluarte", "evaluar tu estado",
        "tu memoria", "tu ipfs", "tu blockchain", "tus subsistemas",
        "aprendizaje", "fase de aprendizaje", "fases de aprendizaje", "entrenamiento",
        "entrenando", "que aprendiste", "qué aprendiste", "como aprendiste",
        "cómo aprendiste", "como fue tu aprendizaje", "cómo fue tu aprendizaje", "fase",
        "fases", "evolucion", "evolución", "autopoi", "lctrabajando",
        "quien eres", "quién eres", "que eres", "qué eres",
        "que puedes hacer", "qué puedes hacer", "que no puedes", "qué no puedes",
        "cuales son tus limites", "cuáles son tus límites", "tus limites", "tus límites",
        "tus capacidades", "tus habilidades", "cuantas neuronas", "cuántas neuronas",
        "como funcionas", "cómo funcionas", "conocete a ti", "conócete a ti",
        "estas conectada", "estás conectada", "tienes internet", "que modelo eres", "qué modelo eres",
    ]
    return any(clave in p for clave in claves)

def es_peticion_autoconocimiento(prompt: str) -> bool:
    """Detecta preguntas sobre identidad, capacidades y limites."""
    p = (prompt or "").lower()
    claves = [
        "quien eres", "quién eres", "que puedes", "qué puedes",
        "que no puedes", "qué no puedes", "tus limites", "tus límites",
        "tus capacidades", "cuantas neuronas", "cuántas neuronas",
        "como funcionas", "cómo funcionas", "aprendizaje", "fase de aprendizaje",
        "entrenamiento", "que aprendiste", "qué aprendiste", "evolucion", "evolución",
    ]
    return any(clave in p for clave in claves)

def respuesta_autodiagnostico_lucia(prompt: str = "") -> str:
    """Genera la respuesta introspectiva completa y estructurada de LucIA."""
    resumen = ejecutar_diagnostico()
    return f"He completado el diagnóstico en profundidad de mi arquitectura y subsistemas:\n\n{resumen}"

if __name__ == "__main__":
    print(ejecutar_diagnostico())
