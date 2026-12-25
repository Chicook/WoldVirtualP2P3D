"""
subsistema_evolutivo.py - Subsistema de Autopoiesis y Evolución Autónoma de LucIA
================================================================================
Implementa la arquitectura evolutiva de 4 fases para la cognición de LucIA:

  ┌──────────────────────────────────────────────────────────────┐
  │  Fase 1: Agente Ciego (Solo ejecuta comandos aislados)       │  [SUPERADA]
  │  Fase 2: Mapa Propioceptivo (Reconoce todo su ecosistema)    │  [CONSOLIDADA]
  │  Fase 3: Auto-diagnóstico (Detecta discrepancias en su ser)  │  [ACTIVA]
  │  Fase 4: Auto-reparación y Evolución Autónoma                │  [OBJETIVO VIVO]
  └──────────────────────────────────────────────────────────────┘

Todo artefacto de reparación, partición o reporte se escribe estrictamente en:
  E:\\WoldVirtualP2P3D\\VersionDesesion\\CONTRRF\\CONTRUCCION\\LCtrabajando
"""
from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Final, List, Optional, Set, Tuple

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.SBSTM.Evolutivo")

# ─── RESOLUCION DE RUTAS Y CONSTANTES ─────────────────────────────────────────
PAQUETE_DIR: Final[Path] = Path(__file__).resolve().parent.parent
SRC_DIR: Final[Path] = PAQUETE_DIR.parent
ROOT_DIR: Final[Path] = SRC_DIR.parent
CONTRRF_DIR: Final[Path] = ROOT_DIR.parent
LCTRABAJANDO_DIR: Final[Path] = CONTRRF_DIR.parent / "LCtrabajando"

if not LCTRABAJANDO_DIR.exists():
    try:
        LCTRABAJANDO_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

EXTENSIONES_ECOSISTEMA: Final[tuple] = (
    ".py", ".gd", ".cs", ".md", ".json", ".tscn", ".tres",
    ".gdshader", ".xaml", ".csproj", ".ps1", ".bat", ".sh",
)


# ═════════════════════════════════════════════════════════════════════════════
# FASE 1: AGENTE CIEGO (EJECUCIÓN DE COMANDOS AISLADOS)
# ═════════════════════════════════════════════════════════════════════════════
class FaseAgenteCiego:
    """Fase 1: Capacidad base determinista de ejecutar comandos aislados.

    Proporciona un entorno controlado para disparar comandos sin necesidad
    de comprender la totalidad del sistema, auditando cada llamada en frío.
    """

    def __init__(self) -> None:
        self.historial_ejecuciones: List[Dict[str, Any]] = []

    def ejecutar_comando_aislado(
        self, comando: str, parametros: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Ejecuta un comando atómico y audita el resultado."""
        parametros = parametros or {}
        inicio = time.time()
        exito = False
        salida: Any = None
        error_msg = ""

        try:
            if comando == "crear_directorio":
                ruta = Path(parametros.get("ruta", ""))
                ruta.mkdir(parents=True, exist_ok=True)
                salida = str(ruta)
                exito = True
            elif comando == "escribir_archivo":
                ruta = Path(parametros.get("ruta", ""))
                contenido = parametros.get("contenido", "")
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.write_text(contenido, encoding="utf-8")
                salida = f"{ruta.name} ({len(contenido)} bytes)"
                exito = True
            elif comando == "verificar_sintaxis_py":
                codigo = parametros.get("codigo", "")
                ast.parse(codigo)
                salida = "Sintaxis Python válida"
                exito = True
            else:
                error_msg = f"Comando aislado '{comando}' no reconocido"
        except Exception as exc:
            error_msg = str(exc)

        duracion = time.time() - inicio
        registro = {
            "timestamp": datetime.now().isoformat(),
            "fase": "Fase 1 · Agente Ciego",
            "comando": comando,
            "parametros": parametros,
            "exito": exito,
            "salida": salida,
            "error": error_msg,
            "duracion_ms": round(duracion * 1000, 2),
        }
        self.historial_ejecuciones.append(registro)
        return registro


# ═════════════════════════════════════════════════════════════════════════════
# FASE 2: MAPA PROPIOCEPTIVO (RECONOCIMIENTO DEL ECOSISTEMA)
# ═════════════════════════════════════════════════════════════════════════════
class FaseMapaPropioceptivo:
    """Fase 2: Mapa propioceptivo y cartografía somatosensorial de LucIA.

    Mantiene un censo holístico de los 1200+ archivos, sus pesos neuronales
    en runtime, la estructura de paquetes y la memoria sináptica consolidada.
    """

    def __init__(self, raiz: Optional[Path] = None) -> None:
        self.raiz = raiz or ROOT_DIR
        self.censo_archivos: List[Dict[str, Any]] = []
        self.conteo_extensiones: Dict[str, int] = {}
        self.lineas_totales: int = 0
        self.estado_sinaptico: Dict[str, Any] = {}
        self.ultimo_censo_ts: float = 0.0

    def construir_mapa(self, forzar_recarga: bool = False) -> Dict[str, Any]:
        """Escanea y cartografía la infraestructura completa del proyecto."""
        ahora = time.time()
        if not forzar_recarga and self.censo_archivos and (ahora - self.ultimo_censo_ts < 300):
            return self.obtener_resumen_mapa()

        archivos = []
        conteo_ext: Dict[str, int] = {}
        total_lineas = 0

        # 1. Intentar cargar desde inventario existente si está disponible
        inv_path = LCTRABAJANDO_DIR / "inventario_codigo.json"
        if inv_path.exists() and not forzar_recarga:
            try:
                datos_inv = json.loads(inv_path.read_text(encoding="utf-8"))
                for item in datos_inv.get("archivos", []):
                    ext = Path(item["ruta"]).suffix.lower()
                    conteo_ext[ext] = conteo_ext.get(ext, 0) + 1
                    total_lineas += item.get("lineas", 0)
                    archivos.append({
                        "nombre": item.get("nombre", Path(item["ruta"]).name),
                        "ruta": item.get("ruta"),
                        "extension": ext,
                        "lineas": item.get("lineas", 0),
                        "tam_bytes": item.get("tam_bytes", 0),
                        "excede_presupuesto": item.get("lineas", 0) > 450,
                    })
                if archivos:
                    self.censo_archivos = archivos
                    self.conteo_extensiones = conteo_ext
                    self.lineas_totales = total_lineas
                    self.ultimo_censo_ts = ahora
                    self.estado_sinaptico = self._inspeccionar_memoria_sinaptica()
                    return self.obtener_resumen_mapa()
            except Exception:
                pass

        # 2. Escaneo rápido de directorios clave (excluyendo LCtrabajando y temporales)
        directorios_escaneo = [SRC_DIR, ROOT_DIR / "STM_RFC"]
        for base in directorios_escaneo:
            if not base.exists():
                continue
            for ruta in base.rglob("*"):
                if not ruta.is_file():
                    continue
                sufijo = ruta.suffix.lower()
                if sufijo not in EXTENSIONES_ECOSISTEMA:
                    continue
                partes_lower = [p.lower() for p in ruta.parts]
                if any(p in partes_lower for p in (".git", "__pycache__", ".venv", "bin", "obj", ".godot", "lctrabajando", "actualizacion")):
                    continue

                try:
                    tam = ruta.stat().st_size
                    # Conteo rápido de saltos de línea sin cargar todo en memoria
                    with open(ruta, "rb") as f:
                        n_lineas = sum(chunk.count(b"\n") for chunk in iter(lambda: f.read(65536), b""))
                except Exception:
                    n_lineas = 0
                    tam = 0

                conteo_ext[sufijo] = conteo_ext.get(sufijo, 0) + 1
                total_lineas += n_lineas

                archivos.append({
                    "nombre": ruta.name,
                    "ruta": str(ruta),
                    "extension": sufijo,
                    "lineas": n_lineas,
                    "tam_bytes": tam,
                    "excede_presupuesto": n_lineas > 450,
                })

        self.censo_archivos = archivos
        self.conteo_extensiones = conteo_ext
        self.lineas_totales = total_lineas
        self.ultimo_censo_ts = ahora
        self.estado_sinaptico = self._inspeccionar_memoria_sinaptica()

        return self.obtener_resumen_mapa()

    def _inspeccionar_memoria_sinaptica(self) -> Dict[str, Any]:
        """Carga el último snapshot de pesos en LCtrabajando."""
        if not LCTRABAJANDO_DIR.exists():
            return {"disponible": False, "motivo": "LCtrabajando no existe"}

        snapshots = sorted(
            LCTRABAJANDO_DIR.glob("pesos_runtime_lucia_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not snapshots:
            return {"disponible": False, "motivo": "Sin snapshots de pesos"}

        ultimo = snapshots[0]
        try:
            datos = json.loads(ultimo.read_text(encoding="utf-8"))
            meta = datos.get("metadatos", {})
            return {
                "disponible": True,
                "archivo_snapshot": ultimo.name,
                "fecha": datos.get("fecha"),
                "pasos_totales": datos.get("pasos_entrenamiento", 0),
                "deriva_muon": datos.get("deriva_acumulada", 0.0),
                "q_delta": meta.get("q_learning", {}).get("delta_q", 0.0),
                "gsnr": meta.get("gsnr", 0.0),
                "entropia": meta.get("entropia_shannon", 0.0),
                "total_neuronas": datos.get("total_neuronas", 50),
            }
        except Exception as err:
            return {"disponible": False, "motivo": str(err)}

    def obtener_resumen_mapa(self) -> Dict[str, Any]:
        """Devuelve una instantánea estructurada del mapa propioceptivo."""
        excedidos = [a for a in self.censo_archivos if a["excede_presupuesto"]]
        return {
            "total_archivos": len(self.censo_archivos),
            "lineas_totales": self.lineas_totales,
            "extensiones": self.conteo_extensiones,
            "archivos_exceden_450": len(excedidos),
            "lista_excedidos": [f"{e['nombre']} ({e['lineas']} líneas)" for e in excedidos[:15]],
            "sinapsis": self.estado_sinaptico,
        }


# ═════════════════════════════════════════════════════════════════════════════
# FASE 3: AUTO-DIAGNÓSTICO (DETECCIÓN DE DISCREPANCIAS EN SU SER)
# ═════════════════════════════════════════════════════════════════════════════
class FaseAutoDiagnostico:
    """Fase 3: Detector activo de discrepancias internas e introspección.

    Compara la realidad del código y las sinapsis contra las expectativas
    de salud: límites de líneas, balance sintáctico, deriva de gradientes
    y coherencia entre los componentes del metaverso y de la infraestructura.
    """

    def __init__(self, mapa: FaseMapaPropioceptivo) -> None:
        self.mapa = mapa

    def diagnosticar_discrepancias(self) -> Dict[str, Any]:
        """Ejecuta una inspección integral y detecta discrepancias en su ser."""
        info_mapa = self.mapa.construir_mapa()
        discrepancias: List[Dict[str, Any]] = []

        # 1. Discrepancia estructural: Límites de presupuesto de código (> 450 líneas)
        for item in self.mapa.censo_archivos:
            if item["excede_presupuesto"] and item["extension"] == ".py":
                discrepancias.append({
                    "tipo": "PRESUPUESTO_LINEAS",
                    "severidad": "MODERADA",
                    "archivo": item["nombre"],
                    "ruta": item["ruta"],
                    "detalle": f"{item['lineas']} líneas (límite arquitectónico 450 líneas)",
                    "accion_recomendada": "particion_modular",
                })

        # 2. Discrepancia sintáctica: Verificación de sintaxis Python en archivos clave
        for item in self.mapa.censo_archivos:
            if item["extension"] == ".py" and ("SBSTM" in item["ruta"] or "STM_RFC" in item["ruta"]):
                try:
                    codigo = Path(item["ruta"]).read_text(encoding="utf-8", errors="replace")
                    ast.parse(codigo)
                except SyntaxError as syn_err:
                    discrepancias.append({
                        "tipo": "ERROR_SINTAXIS",
                        "severidad": "CRITICA",
                        "archivo": item["nombre"],
                        "ruta": item["ruta"],
                        "detalle": f"Línea {syn_err.lineno}: {syn_err.msg}",
                        "accion_recomendada": "correccion_sintactica_inmediata",
                    })
                except Exception:
