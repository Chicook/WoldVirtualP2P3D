"""Fachada de compatibilidad hacia la implementación canónica en ``.dev``.

Se conserva la ruta histórica del paquete STM_DEF para no romper llamadas
existentes. La política y el lector viven en CONTRUCCION/.dev/modulos/conflictos.
"""
from __future__ import annotations

import sys
from pathlib import Path


def _cargar_implementacion() -> None:
    for padre in Path(__file__).resolve().parents:
        raiz_dev = padre / ".dev"
        if raiz_dev.joinpath("modulos", "conflictos", "provenance.py").is_file():
            texto = str(raiz_dev)
            if texto not in sys.path:
                sys.path.insert(0, texto)
            return
    raise ImportError("No se encontró la implementación canónica de auditoría en .dev")


_cargar_implementacion()
from modulos.conflictos.provenance import (  # noqa: E402
    VERSION_ESQUEMA,
    LIMITE_EVIDENCIA_BYTES,
    auditar_evidencia,
    leer_y_auditar_evidencia,
    capturar_identidad_commit,
)

__all__ = [
    "VERSION_ESQUEMA", "LIMITE_EVIDENCIA_BYTES", "auditar_evidencia",
    "leer_y_auditar_evidencia", "capturar_identidad_commit",
]
