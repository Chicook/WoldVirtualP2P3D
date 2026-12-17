"""Subsistema de diagnóstico de conflictos y verificaciones."""

from .git_merge import simular_merge
from .log_parser import analizar_salida_verificacion
from .markers import detectar_marcadores_conflicto
from .orchestrator import diagnosticar

__all__ = [
    "simular_merge", "analizar_salida_verificacion",
    "detectar_marcadores_conflicto", "diagnosticar",
]
