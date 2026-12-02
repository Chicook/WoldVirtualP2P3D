"""[ES] Paquete ``STMMDL`` — Modelos y módulos de cableado, comunidad P2P, orquestación, comandos y puente LucIA.
[EN] ``STMMDL`` package — Wiring hub, P2P community, orchestration, commands, and LucIA bridge modules.

Exporta / Exports:
  - ``LcStm``: Hub principal de subsistemas y servidor TCP/NDJSON (puerto 9875).
  - ``Comunidad``: Gestor de comunidad P2P, pruebas de presencia y propuestas (puerto 9876).
  - ``GestorEntornoSeguro``: Carga aislada de credenciales y variables ``.env``.
  - ``OrquestadorSistemaLucIA``: Orquestador maestro de subsistemas de LucIA.
  - ``ContextoOrquestadorLucIA``: Gestor de contexto (``with``) para pruebas/invocación.
  - ``logger``: Logger principal de comandos LucIA.
  - ``LucIAComandos``: Máquina de comandos autónomos (RFPRMN).
  - ``LucIAPlanificador``: Planificador con señal neuronal y presupuesto de tiempo.
  - ``LucIAIPFS``: Publicación y recuperación de pesos en nodo IPFS.
  - ``LucIAServidor3D``: Puente TCP/NDJSON hacia el servidor 3D de Godot.
  - ``SistemaPuenteYArranque``: Contenedor unificado del puente conversacional, diagnóstico y arranque.
  - ``LucIAPuenteComandos``: Puente conversacional RFPRMN.
  - ``obtener_diagnostico_orquestador``: Reporte de salud del stack.
  - ``main``: Punto de entrada principal del orquestador.
"""

from __future__ import annotations

from .MDstm1 import Comunidad, LcStm
from .MDstm2 import (
    ContextoOrquestadorLucIA,
    GestorEntornoSeguro,
    OrquestadorSistemaLucIA,
    logger,
)
from .MDstm3 import (
    LucIAComandos,
    LucIAIPFS,
    LucIAPlanificador,
    LucIAServidor3D,
)
from .MDstm4 import (
    LucIAPuenteComandos,
    SistemaPuenteYArranque,
    main,
    obtener_diagnostico_orquestador,
)

__all__ = [
    "LcStm",
    "Comunidad",
    "GestorEntornoSeguro",
    "OrquestadorSistemaLucIA",
    "ContextoOrquestadorLucIA",
    "logger",
    "LucIAComandos",
    "LucIAPlanificador",
    "LucIAIPFS",
    "LucIAServidor3D",
    "SistemaPuenteYArranque",
    "LucIAPuenteComandos",
    "obtener_diagnostico_orquestador",
    "main",
]
