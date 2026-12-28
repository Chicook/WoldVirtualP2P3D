"""autodiagnostico.py — Subsistema de Autodiagnóstico e Introspección de LucIA
=============================================================================
Permite a LucIA inspeccionar en profundidad su propio sistema en tiempo real:
  - Subsistemas activos (Blockchain, Transductor 50 neuronas, Red neuronal, IPFS)
  - Modelos locales y remotos disponibles (Ollama / OpenRouter :free)
  - Integridad estructural del código (límite 450 líneas, imports circulares)
  - Registro de errores capturados en tiempo de ejecución (SBSTM.gestor_errores)
  - Presión de memoria del proceso en MB (telemetría de salud de sesión)
  - Generación de informe formateado apto para terminal o inyección a LLM
"""
from __future__ import annotations

import importlib.util as _importlib_util
import sys
from pathlib import Path
from typing import Any, Dict, Optional

SRC_DIR: Path = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


_RUTA_BLK7STM3 = (
    Path(__file__).resolve().parents[5]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK7STM3.py"
)
_clave = "_stm_blk7stm3"
_blk7: Any
if _clave in sys.modules:
    _blk7 = sys.modules[_clave]
else:
    _spec = _importlib_util.spec_from_file_location(_clave, _RUTA_BLK7STM3)
    if _spec is None or _spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK7STM3}")
    _blk7 = _importlib_util.module_from_spec(_spec)
    sys.modules[_clave] = _blk7
    _spec.loader.exec_module(_blk7)

_ram_proceso_mb = _blk7._ram_proceso_mb


class AutodiagnosticoLucIA(_blk7.AutodiagnosticoLucIA):
    """Motor de inspeccion introspectiva; la logica vive en BLK7STM3."""

    def __init__(self, src_dir: Optional[Path] = None) -> None:
        super().__init__(src_dir=src_dir or SRC_DIR)

    def generar_resumen_texto(self) -> str:
        """Genera un resumen técnico riguroso y conciso para responder al usuario."""
        diag = self.ejecutar_diagnostico_completo()
        dur = f"{diag['duracion_ms']} ms"
        modelos_str = ", ".join(diag['modelos_ia']['modelos_locales']) if diag['modelos_ia']['modelos_locales'] else "ninguno"
        lineas = [
            "=== REPORTE DE AUTODIAGNÓSTICO PROFUNDO DEL SISTEMA LUCIA ===",
            f"Salud General: {diag['salud_general']} (Tiempo de análisis: {dur})",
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
            f"   • Pesos sin actualizar: {diag['red_neuronal'].get('pesos_sin_actualizar')} | Pasos sesión: {diag['red_neuronal'].get('pasos_sesion')}",
            f"   • Derivada sináptica Muon: {diag['red_neuronal'].get('deriva_acumulada')}",
            f"   • Tono cognitivo inferido: {diag['red_neuronal'].get('tono_inferido')}",
        ]
        try:
            from SBSTM.SistemasLC.STM_SBTM_2.self_context import obtener_telemetria_aprendizaje
            ap = obtener_telemetria_aprendizaje()
            if ap.get("activo"):
                lineas.extend([
                    f"   • Aprendizaje continuo en runtime: ACTIVO ({ap['pasos_totales']} pasos, {ap['total_snapshots']} snapshots)",
                    f"   • Telemetría Muon/Q-Learning: deriva={ap['deriva_muon']:.6f} | delta_q={ap['delta_q']:.5f} | eps={ap['epsilon_q']}",
                    f"   • Arquitectura evolutiva: {ap.get('fases_evolutivas', '4 Fases')}",
                ])
        except Exception:
            pass
        lineas.extend([
            "",
            "3. SUBSISTEMAS DE IA:",
            f"   • Ollama Local: {'ACTIVO' if diag['modelos_ia']['ollama_activo'] else 'INACTIVO'}",
            f"   • Modelos locales detectados: {modelos_str}",
            f"   • OpenRouter :free: {'CONECTADO' if diag['modelos_ia']['openrouter_activo'] else 'DESCONECTADO'}",
            f"   • Modelos remotos disponibles: {diag['modelos_ia']['modelos_free_total']}",
            "",
            "4. INTEGRIDAD ESTRUCTURAL DEL CÓDIGO:",
            f"   • Archivos analizados: {diag['integridad_codigo']['total_archivos_py']}",
            f"   • Archivos > 450 líneas: {len(diag['integridad_codigo']['archivos_excedidos'])}",
        ])
        for exc in diag['integridad_codigo']['archivos_excedidos']:
            lineas.append(f"     - {exc['archivo']} ({exc['lineas']} líneas)")

        lineas.extend([
            "",
            "5. REGISTRO DE ERRORES RUNTIME:",
            f"   • Errores capturados: {diag['errores_runtime']['total_errores_registrados']}",
        ])
        for err in diag['errores_runtime']['ultimos']:
            lineas.append(f"     - [{err.get('tipo')}] {err.get('contexto')}: {err.get('mensaje')}")

        mem = diag.get("presion_memoria", {})
        ram_val = mem.get("ram_mb", -1.0)
        ram_str = f"{ram_val} MB" if ram_val >= 0 else "no disponible"
        lineas.extend([
            "",
            "6. TELEMETRÍA DE RECURSOS (Fase 6):",
            f"   • RAM proceso: {ram_str} (umbral advertencia: {mem.get('limite_mb', 150)} MB)",
            f"   • Estado de presión: {mem.get('estado', 'desconocido')}",
        ])
        ext = diag.get("subsistemas_extra", {})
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


def ejecutar_diagnostico() -> str:
    """Punto de acceso rápido: ejecuta el diagnóstico y devuelve el texto formateado."""
    return AutodiagnosticoLucIA().generar_resumen_texto()


def obtener_datos_diagnostico() -> Dict[str, Any]:
    """Punto de acceso con datos estructurados para paneles STYLOS."""
    return AutodiagnosticoLucIA().ejecutar_diagnostico_completo()


def es_peticion_diagnostico(prompt: str) -> bool:
    """Detecta si la consulta del usuario solicita introspección o autodiagnóstico del sistema."""
    p = (prompt or "").lower()
    claves = [
        "diagnostico", "diagnóstico", "autodiagnostico", "autodiagnóstico",
        "que funciona y que no", "qué funciona y qué no", "estado del sistema",
        "salud del sistema", "como estas internamente", "cómo estás internamente",
        "revisa tu sistema", "analiza tu sistema", "inspecciona tu sistema",
        "analizarte", "analizate", "examinarte", "examinate",
        "analisis de ti", "análisis de ti", "chequea tus subsistemas",
        "revisate", "revísate", "evaluarte", "evaluar tu estado",
        "tu memoria", "tu ipfs", "tu blockchain", "tus subsistemas",
        # Aprendizaje, evolucion e introspeccion
        "aprendizaje", "fase de aprendizaje", "fases de aprendizaje",
        "entrenamiento", "entrenando", "que aprendiste", "qué aprendiste",
        "como aprendiste", "cómo aprendiste", "como fue tu aprendizaje", "cómo fue tu aprendizaje",
        "fase", "fases", "evolucion", "evolución", "autopoi", "lctrabajando",
        # Autoconocimiento "conocete a ti misma"
        "quien eres", "quién eres", "que eres", "qué eres",
        "que puedes hacer", "qué puedes hacer", "que no puedes",
        "qué no puedes", "cuales son tus limites", "cuáles son tus límites",
        "tus limites", "tus límites", "tus capacidades", "tus habilidades",
        "cuantas neuronas", "cuántas neuronas", "como funcionas",
        "cómo funcionas", "conocete a ti", "conócete a ti",
        "estas conectada", "estás conectada", "tienes internet",
        "que modelo eres", "qué modelo eres",
    ]
    return any(c in p for c in claves)


def es_peticion_autoconocimiento(prompt: str) -> bool:
    """Detecta preguntas sobre identidad/capacidades/limites (conocete a ti misma)."""
    p = (prompt or "").lower()
    claves = [
        "quien eres", "quién eres", "que puedes", "qué puedes",
        "que no puedes", "qué no puedes", "tus limites", "tus límites",
        "tus capacidades", "cuantas neuronas", "cuántas neuronas",
        "como funcionas", "cómo funcionas", "aprendizaje", "fase de aprendizaje",
        "entrenamiento", "que aprendiste", "qué aprendiste", "evolucion", "evolución",
    ]
    return any(c in p for c in claves)


def respuesta_autodiagnostico_lucia(prompt: str = "") -> str:
    """Genera la respuesta introspectiva completa y estructurada de LucIA."""
    resumen = ejecutar_diagnostico()
    return f"He completado el diagnóstico en profundidad de mi arquitectura y subsistemas:\n\n{resumen}"


__all__ = [
    "AutodiagnosticoLucIA",
    "ejecutar_diagnostico",
    "obtener_datos_diagnostico",
    "es_peticion_diagnostico",
    "es_peticion_autoconocimiento",
    "respuesta_autodiagnostico_lucia",
]

if __name__ == "__main__":
    print(ejecutar_diagnostico())
