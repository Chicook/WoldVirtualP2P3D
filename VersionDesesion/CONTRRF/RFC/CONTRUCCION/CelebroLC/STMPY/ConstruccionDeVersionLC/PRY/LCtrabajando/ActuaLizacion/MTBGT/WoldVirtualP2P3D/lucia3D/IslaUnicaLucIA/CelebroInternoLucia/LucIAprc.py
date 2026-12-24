# =============================================================================
# IMPORTACIÓN CANÓNICA DE mainLCSTM (Orquestador Central Cognitivo de LucIA)
# Conforme a la jerarquía modular de rutas de .dev y TLLDCD
# Permite a LucIA tener pleno control de su avatar 3D como en el experimento Eco del MIT.
# =============================================================================
import sys
from pathlib import Path

_DIR_ACTUAL = Path(__file__).resolve().parent
_SRC_DIR = _DIR_ACTUAL.parents[4]  # TLLDCD/src
_DEV_DIR = _DIR_ACTUAL.parents[6] / ".dev"

for _directorio_adicional in (str(_SRC_DIR), str(_DEV_DIR)):
    if _directorio_adicional not in sys.path:
        sys.path.insert(0, _directorio_adicional)

try:
    from STMGNRL.SistemaGeneral import mainLCSTM
except (ImportError, ValueError):
    mainLCSTM = None

"""
SeguridadNeuronal - Módulo de seguridad matemáticamente robusto para LucIA
===========================================================================
Implementa:
  - Entropía de Shannon para detección de anomalías
  - Red neuronal MLP (2 capas ocultas) para clasificación de amenazas
  - Aprendizaje online del MLP (retropropagación con recorte de gradiente)
  - Distancia de Mahalanobis diagonal para detectar vectores fuera de baseline
  - Umbral adaptativo bayesiano (Teorema de Bayes)
  - Control estadístico de proceso: EWMA + CUSUM bilateral
  - Hash de integridad SHA-256
  - Firma HMAC y derivación HKDF (RFC 5869) por módulo
  - Anti-replay con nonce aleatorio y ventana temporal (TTL)
  - Limitador de tasa por cubo de fichas (token bucket)
  - Sistema de cuarentena con puntuación de riesgo exponencial
  - Narración en español para el avatar 3D de LucIA
"""

import math
import hashlib
import hmac as _hmac
import json
import time
import random
import os
import socket
import threading as _threading
from collections import Counter, deque
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

# Intento de importar numpy; si no está disponible se usa modo fallback puro Python
try:
    import numpy as np
    _NUMPY = True
except ImportError:
    _NUMPY = False


# ---------------------------------------------------------------------------
# Utilidades matemáticas puras (fallback sin numpy)
# ---------------------------------------------------------------------------

def _dot(a, b):
    """Producto punto entre dos vectores (listas) de igual longitud."""
    return sum(x * y for x, y in zip(a, b))

def _mat_vec(M, v):
    """Multiplicación matriz × vector. M es lista de filas (listas)."""
    return [_dot(row, v) for row in M]

def _relu(x):
    """Función de activación ReLU: max(0, x)."""
    if isinstance(x, list):
        return [max(0.0, xi) for xi in x]
    return max(0.0, x)

def _sigmoid(x):
    """
    Función de activación Sigmoid: σ(x) = 1 / (1 + e^(-x))
    Clamp para evitar overflow numérico.
    """
    if isinstance(x, list):
        return [_sigmoid(xi) for xi in x]
    x = max(-500.0, min(500.0, x))
    return 1.0 / (1.0 + math.exp(-x))

def _add_bias(v, b):
    """Suma el vector de bias a un vector de activaciones."""
    return [vi + bi for vi, bi in zip(v, b)]


# ---------------------------------------------------------------------------
# Clase Principal de Seguridad 3D para la DAO y Avatar de LucIA
# ---------------------------------------------------------------------------

class Seguridad3D:
    """
    Clase principal de seguridad neuronal para LucIA en 3D y protección de la DAO.

    Combina técnicas de teoría de la información, aprendizaje automático
    ligero y criptografía para proteger la integridad del cerebro interno
    de LucIA y detectar amenazas en tiempo real. Además de cálculo neuronal 
    que mediante sockets conecta a un GDScript concreto para proteger la DAO,
    orquestando el control del avatar 3D de LucIA conforme al Experimento Eco del MIT.
    """

    ALTURA_MESETA: float = 40.2
    RADIO_PERIMETRO_DAO: float = 31.0
    RADIO_OFICINA_CENTRAL: float = 7.2
    PUERTO_SOCKET_DEFECTO: int = 9099

    ESTACIONES_CARDINALES: dict = {
        "identidad": (0.0, 40.2, 22.0),       # Norte (PlazaRegistroDAO: RegistroNorte)
        "cuenta_unica": (22.0, 40.2, 0.0),    # Este (PlazaRegistroDAO: RegistroEste)
        "huella_equipo": (-22.0, 40.2, 0.0),  # Oeste (PlazaRegistroDAO: RegistroOeste)
        "firma_sesion": (0.0, 40.2, -22.0),   # Sur (PlazaRegistroDAO: RegistroSur)
    }

    def __init__(
        self,
        host: str = "127.0.0.1",
        puerto_socket: int = PUERTO_SOCKET_DEFECTO,
        clave_maestra: str = "LucIA_DAO_Security_3D_MIT_ECO",
        autoiniciar_socket: bool = False
    ):
        self.host: str = host
        self.puerto: int = puerto_socket
        self.clave_maestra: str = clave_maestra
        self.clave_bytes: bytes = clave_maestra.encode("utf-8")
        self.timestamp_inicio: float = time.time()

        # Vinculación al Orquestador Central Cognitivo de LucIA
        self.orquestador_cognitivo = mainLCSTM

        # Referencia perezosa al subsistema de SeguridadNeuronal primitivo
        self._seguridad_neuronal: Optional["SeguridadNeuronal"] = None

        # Red neuronal especializada en la DAO (MLP: entrada 8 -> oculta1 12 -> oculta2 6 -> salida 1)
        self._pesos_dao = self._inicializar_red_dao()

        # Estado del Avatar 3D de LucIA (Modelo de Agente Sintético · Experimento Eco del MIT)
        self.estado_avatar: dict = {
            "expresion": "amable",
            "gesto": "reposo",
            "postura": "de_pie",
            "apertura_boca": 0.0,
            "alerta_activa": False,
            "orientacion_objetivo": [0.0, 40.2, 0.0],
            "ultima_frase": "Sistemas de la DAO del metaverso operativos y protegidos.",
        }

        # Estado de seguridad de la DAO
        self.nivel_salud_dao: float = 100.0  # 0.0 a 100.0
        self.cuarentena_dao: dict = {}
        self.historial_eventos_dao: deque = deque(maxlen=512)

        # Servidor de Sockets TCP NDJSON para conexión bidireccional con GDScript
        self._servidor_socket: Optional[socket.socket] = None
        self._hilo_socket: Optional[_threading.Thread] = None
        self._activo: bool = False
        self._bloqueo = _threading.Lock()

        if autoiniciar_socket:
            self.iniciar_servidor_socket()

    @property
    def subsistema_neuronal(self) -> "SeguridadNeuronal":
        """Obtiene o inicializa de forma segura la instancia de SeguridadNeuronal."""
        if self._seguridad_neuronal is None:
            self._seguridad_neuronal = SeguridadNeuronal(self.clave_maestra)
        return self._seguridad_neuronal

    def _inicializar_red_dao(self) -> dict:
        """Inicializa los pesos de la red neuronal de la DAO usando Xavier y semilla criptográfica."""
        semilla_hex = hashlib.sha256(self.clave_bytes + b"::dao_neural_weights_v3").hexdigest()
        semilla_int = int(semilla_hex[:8], 16)
        rng = random.Random(semilla_int)

        def _xavier(fan_in: int, fan_out: int) -> list:
            limite = math.sqrt(6.0 / (fan_in + fan_out))
            return [[rng.uniform(-limite, limite) for _ in range(fan_in)] for _ in range(fan_out)]

        return {
            "W1": _xavier(8, 12),
            "b1": [0.0] * 12,
            "W2": _xavier(12, 6),
            "b2": [0.0] * 6,
            "W3": _xavier(6, 1),
            "b3": [-0.35],  # sesgo inicial
        }

    def _forward_dao(self, vector_8d: list) -> float:
        """Propagación hacia adelante por el MLP de seguridad de la DAO (8 -> 12 -> 6 -> 1)."""
        z1 = _add_bias(_mat_vec(self._pesos_dao["W1"], vector_8d), self._pesos_dao["b1"])
        a1 = _relu(z1)
        z2 = _add_bias(_mat_vec(self._pesos_dao["W2"], a1), self._pesos_dao["b2"])
        a2 = _relu(z2)
        z3 = _add_bias(_mat_vec(self._pesos_dao["W3"], a2), self._pesos_dao["b3"])
        return _sigmoid(z3[0])

    def construir_vector_dao(
        self,
        actor: str,
        posicion_3d: list,
        estacion: str = "",
        cadencia_req_s: float = 1.0,
        firma_valida: bool = True
    ) -> list:
        """
        Construye un vector normalizado de 8 dimensiones para inferencia neuronal:
        [0] Distancia radial normalizada en plano XZ (0.0 = centro, >1.0 = fuera del atrio)
        [1] Desviación vertical Y normalizada respecto a la meseta (40.2m)
        [2] Distancia euclidiana a la estación cardinal declarada
        [3] Cadencia de peticiones normalizada (token bucket)
        [4] Coherencia de firma criptográfica (0.0 = válida, 1.0 = inválida)
        [5] Entropía de interacción del actor
        [6] Nivel de historial de incidentes
        [7] Deriva acumulada CUSUM / baseline
        """
        x = float(posicion_3d[0]) if len(posicion_3d) > 0 else 0.0
        y = float(posicion_3d[1]) if len(posicion_3d) > 1 else self.ALTURA_MESETA
        z = float(posicion_3d[2]) if len(posicion_3d) > 2 else 0.0

        dist_radial = math.sqrt(x * x + z * z)
        d_norm = min(2.0, dist_radial / self.RADIO_PERIMETRO_DAO)
        desv_y = min(2.0, abs(y - self.ALTURA_MESETA) / 4.0)

        d_estacion = 0.0
        if estacion in self.ESTACIONES_CARDINALES:
            ex, ey, ez = self.ESTACIONES_CARDINALES[estacion]
            d_est = math.sqrt((x - ex)**2 + (y - ey)**2 + (z - ez)**2)
            d_estacion = min(2.0, d_est / 15.0)

        cad_norm = min(2.0, cadencia_req_s / 5.0)
        sig_penalidad = 0.0 if firma_valida else 1.0

        self.subsistema_neuronal.registrar_evento(f"dao_actor:{actor[:16]}")
        entropia = self.subsistema_neuronal.detectar_anomalia_entropia()["entropia"]
        ent_norm = min(1.0, entropia / 4.0)

        incidentes = self.cuarentena_dao.get(actor, {}).get("incidentes", 0)
        inc_norm = min(2.0, incidentes / 5.0)

        cusum_val = min(1.0, max(0.0, self.subsistema_neuronal._cusum_pos / 5.0))

        return [d_norm, desv_y, d_estacion, cad_norm, sig_penalidad, ent_norm, inc_norm, cusum_val]

    def evaluar_seguridad_dao(
        self,
        actor: str,
        posicion_3d: list,
        estacion: str = "",
        firma_valida: bool = True,
        cadencia: float = 1.0
    ) -> dict:
        """
        Evalúa de forma integral la interacción dentro de la DAO usando:
        - Inferencia neuronal con MLP especializado en espacio 3D
        - Distancia de Mahalanobis y CUSUM bilateral
        - Detección de teletransporte o violación de perímetro 3D
        - Generación de comandos para el avatar 3D según el Experimento Eco del MIT
        """
        with self._bloqueo:
            ahora = time.time()
            if actor in self.cuarentena_dao:
                info_q = self.cuarentena_dao[actor]
                if ahora < info_q.get("expira", 0):
                    reaccion = self.control_avatar_eco_mit(
                        estado_seguridad="CUARENTENA",
                        nivel_riesgo=1.0,
                        posicion_intruso=posicion_3d,
                        motivo=f"Entidad en cuarentena activa: {info_q.get('razon')}"
                    )
                    return {
                        "autorizado": False,
                        "riesgo": 1.0,
                        "decision": "CUARENTENA",
                        "motivo": f"Actor en cuarentena hasta {datetime.fromtimestamp(info_q['expira']).isoformat()}",
                        "accion_avatar": reaccion,
                        "color_baliza": "rojo_bloqueo",
                        "halo_estacion": "inactiva"
                    }

            vector_8d = self.construir_vector_dao(actor, posicion_3d, estacion, cadencia, firma_valida)
            p_red = self._forward_dao(vector_8d)

            self.subsistema_neuronal.actualizar_ewma(p_red)
            cusum_res = self.subsistema_neuronal.actualizar_cusum(p_red)

            self.subsistema_neuronal.calibrar_baseline(vector_8d[:6])
            mahal = self.subsistema_neuronal.detectar_anomalia_mahalanobis(vector_8d[:6])

            prob_bayes = self.subsistema_neuronal.actualizar_bayesiano(
                p_red > 0.5 or mahal.get("probabilidad", 0.0) >= 0.5
            )
            riesgo_final = max(p_red, prob_bayes, mahal["probabilidad"])

            if riesgo_final >= 0.70 or not firma_valida:
