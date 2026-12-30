"""
IAFREE.py - SubSistema de Inferencia Gratuita OpenRouter para LucIA (Arquitectura 2026)
========================================================================================
Gestiona el acceso y rotacion automatica de modelos 100% gratuitos de OpenRouter:
  - Registro exhaustivo y actualizado de modelos :free disponibles en la plataforma.
  - Sincronizacion dinamica con la API de OpenRouter (https://openrouter.ai/api/v1/models).
  - Rotacion automatica ante limites de tasa (HTTP 429 Too Many Requests) o 404.
  - Filtro por capacidades: conversacion general, razonamiento, programacion y analisis.
  - Inyeccion del contexto cognitivo de las 50 neuronas activas de Celebro.
  - Modo streaming y modo sincrono con registro de latencia y metricas de consumo $0.00.
  - Integracion transparente con BKSVCB (registro en bloques) y SNSBSTNPRB (sesion).
"""
from __future__ import annotations

import json
import logging
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Final, Generator, List, Optional, Tuple, Union

# ─── VERSION Y METADATOS DEL SUBSISTEMA ──────────────────────────────────────
__version__: Final[str] = "2026.3.1"
__subsystem__: Final[str] = "LucIA-IAFREE-Subsystem"
__author__: Final[str] = "Equipo WoldVirtualP2P3D"

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.SBSTM.IAFREE")

# ─── RUTAS Y UBICACIONES CRITICAS ───────────────────────────────────────────
PACKAGE_ROOT: Final[Path] = Path(__file__).parent.resolve()
CMFG_DIR: Final[Path] = PACKAGE_ROOT.parent.resolve()
CELEBRO_DIR: Final[Path] = CMFG_DIR.parent.resolve()
LC_DIR: Final[Path] = CELEBRO_DIR.parent.resolve()
ROOT_DIR: Final[Path] = LC_DIR.parent.resolve()
ENV_FILE: Final[Path] = ROOT_DIR / ".env"
try:
    from STM_CH.rutas import CACHE_IAFREE as CACHE_FILE
except ImportError:
    CACHE_FILE: Final[Path] = PACKAGE_ROOT / "openrouter_free_cache.json"

# ─── LISTA BASE DE MODELOS GRATUITOS VERIFICADOS (2026-10-12, en vivo) ──────
# Sincronizada con https://openrouter.ai/api/v1/models (15 :free + router).
CATALOGO_MODELOS_GRATUITOS: Final[List[Dict[str, Any]]] = [
    {"id": "openrouter/free", "nombre": "OpenRouter Free Router", "contexto": 200000, "categoria": "general", "descripcion": "Enrutador oficial que auto-selecciona el mejor modelo gratuito."},
    {"id": "liquid/lfm-2.5-2.6b:free", "nombre": "LiquidAI LFM 2.5 2.6B", "contexto": 65536, "categoria": "eficiente", "descripcion": "Pequeno y ultrarrapido, ideal para dialogo corto."},
    {"id": "cohere/north-mini-code:free", "nombre": "Cohere North Mini Code", "contexto": 256000, "categoria": "codigo", "descripcion": "Generacion y refactorizacion de codigo."},
    {"id": "nvidia/nemotron-3.5-lightning:free", "nombre": "NVIDIA Nemotron 3.5 Lightning", "contexto": 1000000, "categoria": "gran_contexto", "descripcion": "1M de contexto con alta velocidad."},
    {"id": "thinkingmachines/inkling-small:free", "nombre": "ThinkingMachines Inkling Small", "contexto": 1048576, "categoria": "eficiente", "descripcion": "Compacto de contexto extendido."},
    {"id": "thinkingmachines/inkling:free", "nombre": "ThinkingMachines Inkling", "contexto": 1048576, "categoria": "gran_contexto", "descripcion": "Contexto extendido de 1M tokens."},
    {"id": "google/gemma-4-31b-it:free", "nombre": "Google Gemma 4 31B Instruct", "contexto": 262144, "categoria": "instruccion", "descripcion": "Seguimiento estricto de directrices."},
    {"id": "google/gemma-4-26b-a4b-it:free", "nombre": "Google Gemma 4 26B A4B", "contexto": 262144, "categoria": "ligero", "descripcion": "Eficiente de baja latencia."},
    {"id": "nvidia/nemotron-3-super-120b-a12b:free", "nombre": "NVIDIA Nemotron 3 Super 120B", "contexto": 262144, "categoria": "razonamiento", "descripcion": "Logica y resolucion analitica profunda."},
    {"id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "nombre": "NVIDIA Nemotron 3 Nano Reasoning", "contexto": 256000, "categoria": "razonamiento", "descripcion": "Razonamiento por pasos."},
    {"id": "nvidia/nemotron-3-ultra-550b-a55b:free", "nombre": "NVIDIA Nemotron 3 Ultra 550B", "contexto": 1000000, "categoria": "pesado", "descripcion": "MoE masivo de coste cero."},
    {"id": "poolside/laguna-s-2.1:free", "nombre": "Poolside Laguna S 2.1", "contexto": 262144, "categoria": "codigo", "descripcion": "Optimizacion de arquitectura de software."},
    {"id": "poolside/laguna-xs-2.1:free", "nombre": "Poolside Laguna XS 2.1", "contexto": 262144, "categoria": "codigo", "descripcion": "Asistencia ultraligera de programacion."},
    {"id": "dots-studio/dots-3-note-preview:free", "nombre": "Dots 3 Note Preview", "contexto": 512000, "categoria": "analisis", "descripcion": "Sintesis y notas estructuradas."},
    {"id": "apodex/apodex-1.1-mini:free", "nombre": "Apodex 1.1 Mini", "contexto": 262144, "categoria": "general", "descripcion": "General compacto y agil."},
    {"id": "nvidia/nemotron-3.5-content-safety:free", "nombre": "NVIDIA Nemotron 3.5 Content Safety", "contexto": 128000, "categoria": "general", "descripcion": "Respuestas alineadas y seguras."},
]


# ─── GESTOR DE ROTACION Y DISPONIBILIDAD DE MODELOS ─────────────────────────
class GestorModelosGratuitos:
    """Administra la lista de modelos gratuitos, pruebas de liveness y conmutacion por error."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.api_key = api_key or self._leer_api_key()
        self._modelos: List[Dict[str, Any]] = list(CATALOGO_MODELOS_GRATUITOS)
        self._indice_activo = 0
        self._fallos_consecutivos: Dict[str, int] = {}
        self._lock = threading.Lock()
        self._ultimo_refresco = 0.0

    def _leer_api_key(self) -> str:
        """Extrae la clave API desde .env (varias ubicaciones) o el entorno."""
        candidatos = [
            ENV_FILE,                       # RFC/.env (histórico)
            LC_DIR / "LC" / ".env",         # RFC/LC/LC/.env (ubicación real)
            LC_DIR / ".env",                # RFC/LC/.env
            PACKAGE_ROOT / ".env",
        ]
        for ruta in candidatos:
            try:
                if ruta.exists():
                    txt = ruta.read_text(encoding="utf-8-sig", errors="replace")
                    for line in txt.splitlines():
                        if line.strip().startswith("OPENROUTER_API_KEY="):
                            clave = line.strip().split("=", 1)[1].strip().strip("'\"")
                            if len(clave) > 10:
                                return clave
            except Exception:
                pass
        try:
            from VersionDesesion.CONTRRF.TLLDCD.src.STM_SGR.STM_CNX.vault_openrouter import obtener_key
            clave_vault = obtener_key()
            if clave_vault and len(clave_vault) > 10:
                return clave_vault
        except Exception:
            pass
        return os.getenv("OPENROUTER_API_KEY", "").strip()

    def obtener_modelo_activo(self) -> Dict[str, Any]:
        """Retorna el modelo que actualmente encabeza la cola de inferencia."""
        with self._lock:
            return self._modelos[self._indice_activo]

    def rotar_al_siguiente_modelo(self, razon: str = "error") -> Dict[str, Any]:
        """Avanza al siguiente modelo gratuito de la lista ante errores o limites de tasa."""
        with self._lock:
            actual = self._modelos[self._indice_activo]["id"]
            self._fallos_consecutivos[actual] = self._fallos_consecutivos.get(actual, 0) + 1
            self._indice_activo = (self._indice_activo + 1) % len(self._modelos)
            nuevo = self._modelos[self._indice_activo]
            logger.warning(
                "Rotacion de modelo gratuito: %s -> %s (Razon: %s)",
                actual, nuevo["id"], razon
            )
            return nuevo

    def seleccionar_por_id(self, modelo_id: str) -> bool:
        """Fija manualmente un modelo especifico por su identificador."""
        with self._lock:
            for idx, m in enumerate(self._modelos):
                if m["id"] == modelo_id or m["id"].split(":")[0] == modelo_id:
                    self._indice_activo = idx
                    return True
            return False

    def listar_modelos(self, categoria: Optional[str] = None) -> List[Dict[str, Any]]:
        """Devuelve los modelos gratuitos registrados, opcionalmente filtrados por categoria."""
        with self._lock:
            if not categoria:
                return list(self._modelos)
            return [m for m in self._modelos if m.get("categoria") == categoria]

    def actualizar_catalogo_online(self) -> int:
        """Sincroniza con la API: agrega free nuevos y purga IDs muertos (404)."""
        ahora = time.time()
        if (ahora - self._ultimo_refresco) < 300.0:
            return len(self._modelos)

        url = "https://openrouter.ai/api/v1/models"
        req = urllib.request.Request(url, headers={"User-Agent": "LucIA-IAFREE-2026"})
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")

        try:
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                vivos = {m.get("id", "") for m in data.get("data", []) if str(m.get("id", "")).endswith(":free")}
                with self._lock:
                    antes = len(self._modelos)
                    self._modelos = [m for m in self._modelos if m["id"] == "openrouter/free" or m["id"] in vivos]
                    purgados = antes - len(self._modelos)
                    existentes = {m["id"] for m in self._modelos}
                    nuevos = 0
                    for m_id in vivos - existentes:
                        self._modelos.append({"id": m_id, "nombre": m_id, "contexto": 131072, "categoria": "descubierto", "descripcion": "Modelo gratuito descubierto en linea."})
                        nuevos += 1
                self._ultimo_refresco = ahora
                logger.info("Catalogo sincronizado: +%d -%d (total %d).", nuevos, purgados, len(self._modelos))
                return len(self._modelos)
        except Exception as exc:
            logger.debug("No se pudo actualizar el catalogo online: %s", exc)
            return len(self._modelos)


# ─── CLIENTE DE INFERENCIA GRATUITA RESILIENTE (IAFREE CLIENT) ──────────────
class ClienteIAFree:
    """Cliente de inferencia para LucIA que garantiza coste cero ($0.00) y alta resiliencia."""

    ENDPOINT_CHAT: Final[str] = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.gestor = GestorModelosGratuitos(api_key=api_key)
        self.temperatura = 0.7
        self.max_tokens = 1536
        self.total_consultas_gratuitas = 0
        self.total_caracteres_recibidos = 0
        self._lock = threading.Lock()

    def esta_autenticado(self) -> bool:
        """Verifica que se cuente con un API token valido de OpenRouter."""
        return bool(self.gestor.api_key and len(self.gestor.api_key) > 10)

    def generar_respuesta(
        self,
        prompt: str,
        contexto_neuronal: Optional[Dict[str, Any]] = None,
        max_reintentos: int = 4,
        stream_en_vivo: bool = True,
    ) -> Tuple[str, str, float]:
        """
        Ejecuta la inferencia utilizando la cola de modelos gratuitos.
        Si un modelo responde con 429 (Too Many Requests), 404 o timeout,
        rota automaticamente al siguiente modelo gratuito disponible sin cobrar dinero.

        Retorna:
          (texto_respuesta, id_modelo_utilizado, latencia_ms)
        """
        if not self.esta_autenticado():
            return ("[IAFREE] Clave OPENROUTER_API_KEY no encontrada en .env", "sin_clave", 0.0)

        contexto = contexto_neuronal or {}
        tono = contexto.get("tono_cognitivo", "analitico")
        valencia = contexto.get("estado_emocional", 0.0)
        sesion_id = str(contexto.get("sesion_id", ""))

        # Memoria conversacional + autoconocimiento vivo (conocete a ti misma)
        bloque_memoria = ""
        try:
            from VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_2.memoria_sesion import get_memoria
            if sesion_id:
                bloque_memoria = get_memoria(sesion_id).resumen_contexto()
        except Exception:
            bloque_memoria = ""
        bloque_self = ""
        try:
            from VersionDesesion.CONTRRF.TLLDCD.src.SBSTM.SistemasLC.STM_SBTM_2.self_context import construir_self_context
            bloque_self = construir_self_context(sesion_id=sesion_id)
        except Exception:
            bloque_self = ""

        prompt_sistema = (
            "Eres LucIA, el sistema cognitivo distribuido de WoldVirtualP2P3D (2026). "
            f"Tu tono neuronal actual es '{tono}' y tu valencia es {valencia:+.2f}. "
            "Responde de forma clara, directa, tecnica y cordial a la solicitud del usuario. "
            "Regla de autoconocimiento: conocete a ti misma — admite tus limites honestamente "
            "(50 neuronas ENRN/RF_EN/RF_SL/RNP/SLRN, Ollama local, OpenRouter :free, blockchain BKSVCB, RAG por keywords); "
            "si no sabes algo di 'no lo se' antes que alucinar; indica la ruta que te genero si te preguntan. "
            "Tienes memoria conversacional (bloque 'Contexto previo' / 'Resumen largo'): usala siempre y "
            "nunca digas que no la tienes. Habla en primera persona, tono natural y cercano. "
            "Responde siempre en español correcto con frases completas y naturales, sin preambulos roboticos."
        )
        if bloque_self:
            prompt_sistema += f"\n{bloque_self}"

        intentos = 0
        while intentos < max_reintentos:
            modelo_actual = self.gestor.obtener_modelo_activo()
            modelo_id = modelo_actual["id"]
            t_inicio = time.perf_counter()

            payload = json.dumps({
                "model": modelo_id,
                "messages": [
                    {"role": "system", "content": prompt_sistema},
                    *([{"role": "system", "content": bloque_memoria}] if bloque_memoria else []),
                    {"role": "user", "content": prompt},
                ],
                "temperature": self.temperatura,
                "max_tokens": self.max_tokens,
                "stream": stream_en_vivo,
            }).encode("utf-8")

            headers = {
                "Authorization": f"Bearer {self.gestor.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://woldvirtualp2p3d.network",
                "X-Title": "LucIA-IAFREE-Subsystem",
                "Connection": "keep-alive",
            }

            req = urllib.request.Request(self.ENDPOINT_CHAT, data=payload, headers=headers, method="POST")
            tokens: List[str] = []

            try:
                with urllib.request.urlopen(req, timeout=25.0) as respuesta:
                    if stream_en_vivo:
                        sys.stdout.write(f"\n\033[96m  LucIA [Free:{modelo_id}] ▶ \033[0m")
                        sys.stdout.flush()
                        for linea in respuesta:
                            linea_str = linea.decode("utf-8").strip()
                            if not linea_str or not linea_str.startswith("data: "):
                                continue
                            raw = linea_str[6:]
                            if raw == "[DONE]":
                                break
                            try:
                                chunk = json.loads(raw)
                                d = chunk["choices"][0]["delta"].get("content", "")
                                if d:
                                    sys.stdout.write(d)
                                    sys.stdout.flush()
                                    tokens.append(d)
                            except Exception:
                                continue
                        sys.stdout.write("\n")
                        sys.stdout.flush()
                    else:
                        data = json.loads(respuesta.read().decode("utf-8"))
                        texto = data["choices"][0]["message"]["content"]
                        tokens.append(texto)

                latencia = (time.perf_counter() - t_inicio) * 1000.0
