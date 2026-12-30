"""Orquestación del reporte; sin resolución automática ni efectos de escritura."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping

from .git_merge import simular_merge
from .log_parser import analizar_salida_verificacion
from .markers import detectar_marcadores_conflicto


def diagnosticar(repo: Path, base: str, head: str,
                 salidas: Mapping[str, str] | None = None) -> Dict[str, Any]:
    merge = simular_merge(repo, base, head)
    marcadores = detectar_marcadores_conflicto(repo)
    checks = {nombre: analizar_salida_verificacion(texto, fuente=nombre)
              for nombre, texto in (salidas or {}).items()}
    total_errores = sum(resultado["errores"] for resultado in checks.values())
    bloquea = bool(
        merge["conflictos"]
        or merge["estado"] in {"resultado_ambiguo", "historias_sin_ancestro_comun"}
        or marcadores["hallazgos"] or marcadores["incompleto"] or total_errores
    )
    return {"schema_version": 1, "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "completo": not marcadores["incompleto"], "bloquea": bloquea, "merge": merge,
            "marcadores_checkout": marcadores, "checks": checks}


__all__ = ["diagnosticar"]
