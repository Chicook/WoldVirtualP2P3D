"""Cobertura por paquete a partir del ``coverage.json`` de pytest-cov.

La suite del taller se ejecuta con::

    pytest tests --cov --cov-report=json:.dev/build/runtime/coverage.json

Este módulo agrupa los ficheros por su primer componente (paquete de primer
nivel bajo ``src``), calcula el porcentaje ponderado por sentencias y lo
compara con una línea base para detectar regresiones.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from .rutas import BUILD_RUNTIME_DIR, DEV_DIR, TLLDCD_SRC, VENV_PYTHON

COVERAGE_JSON = BUILD_RUNTIME_DIR / "coverage.json"
BASELINE_JSON = DEV_DIR / "cobertura_baseline.json"
RCFILE = DEV_DIR / "coveragerc"
TOLERANCIA_PP = 0.5


def _cargar(ruta: Path | None = None) -> Dict[str, object]:
    destino = Path(ruta) if ruta else COVERAGE_JSON
    if not destino.is_file():
        raise FileNotFoundError(f"No existe el coverage.json: {destino}")
    return json.loads(destino.read_text(encoding="utf-8"))


def resumen_por_paquete(ruta: Path | None = None) -> Dict[str, Dict[str, float]]:
    """Devuelve {paquete: {porcentaje, cubiertas, total}}."""
    datos = _cargar(ruta)
    acumulado: Dict[str, List[int]] = {}

    for archivo, info in datos.get("files", {}).items():
        partes = Path(archivo).parts
        if not partes:
            continue
        paquete = partes[0]
        resumen = info.get("summary", {})
        cubiertas = int(resumen.get("covered_lines", 0))
        total = int(resumen.get("num_statements", 0))
        if total <= 0:
            continue
        cub, tot = acumulado.setdefault(paquete, [0, 0])
        acumulado[paquete] = [cub + cubiertas, tot + total]

    resultado: Dict[str, Dict[str, float]] = {}
    for paquete, (cubiertas, total) in sorted(acumulado.items()):
        resultado[paquete] = {
            "porcentaje": round(100.0 * cubiertas / total, 2) if total else 0.0,
            "cubiertas": cubiertas,
            "total": total,
        }
    return resultado


def guardar_baseline(ruta: Path | None = None, destino: Path | None = None) -> Path:
    destino = Path(destino) if destino else BASELINE_JSON
    resumen = resumen_por_paquete(ruta)
    destino.write_text(
        json.dumps({k: v["porcentaje"] for k, v in resumen.items()}, indent=2),
        encoding="utf-8",
    )
    return destino


def verificar_cobertura(
    ruta: Path | None = None, baseline: Path | None = None
) -> Tuple[bool, List[str], Dict[str, Dict[str, float]]]:
    """Compara con la línea base; devuelve (ok, regresiones, resumen)."""
    resumen = resumen_por_paquete(ruta)
    linea = Path(baseline) if baseline else BASELINE_JSON
    if not linea.is_file():
        return False, [f"falta la línea base: {linea} (genera con --guardar)"], resumen

    base = json.loads(linea.read_text(encoding="utf-8"))
    regresiones: List[str] = []
    for paquete, valor in base.items():
        actual = resumen.get(paquete, {}).get("porcentaje", 0.0)
        if actual + TOLERANCIA_PP < float(valor):
            regresiones.append(
                f"{paquete}: {actual:.2f}% < {float(valor):.2f}% (base, tolerancia {TOLERANCIA_PP} pp)"
            )
    return not regresiones, regresiones, resumen


def formatear_cobertura(resumen: Dict[str, Dict[str, float]]) -> str:
    lineas = [f"{'paquete':<28}{'%':>8}{'cubiertas':>11}{'total':>9}"]
    lineas.append("-" * 56)
    cubiertas = sum(v["cubiertas"] for v in resumen.values())
    total = sum(v["total"] for v in resumen.values())
    for paquete, valor in resumen.items():
        lineas.append(
            f"{paquete:<28}{valor['porcentaje']:>7.2f}%{int(valor['cubiertas']):>11}{int(valor['total']):>9}"
        )
    lineas.append("-" * 56)
    global_pct = 100.0 * cubiertas / total if total else 0.0
    lineas.append(f"{'TOTAL':<28}{global_pct:>7.2f}%{cubiertas:>11}{total:>9}")
    return "\n".join(lineas)


def rutas_por_defecto() -> Dict[str, str]:
    return {
        "coverage_json": str(COVERAGE_JSON),
        "baseline": str(BASELINE_JSON),
        "src": str(TLLDCD_SRC),
        "rcfile": str(RCFILE),
    }


def entorno_cobertura() -> Dict[str, str]:
    """Variables para que coverage use el rc de .dev y escriba en .dev/build."""
    entorno = dict(os.environ)
    entorno["COVERAGE_RCFILE"] = str(RCFILE)
    entorno["COVERAGE_FILE"] = str(BUILD_RUNTIME_DIR / ".coverage")
    entorno.setdefault("PYTHONPYCACHEPREFIX", str(DEV_DIR / "pycache"))
    return entorno


def ejecutar_suite(extra: List[str] | None = None) -> Tuple[bool, str]:
    """Ejecuta la suite del taller con cobertura y el rc canónico de .dev."""
    python = VENV_PYTHON if VENV_PYTHON.is_file() else Path(sys.executable)
    BUILD_RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    argumentos = [
        str(python), "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
        "--cov", f"--cov-report=json:{COVERAGE_JSON}", "--cov-fail-under=0",
        "--basetemp", str(BUILD_RUNTIME_DIR / "pytest-tmp"),
    ]
    if extra:
        argumentos.extend(extra)

    resultado = subprocess.run(
        argumentos,
        cwd=str(TLLDCD_SRC),
        env=entorno_cobertura(),
        capture_output=True,
        text=True,
        errors="replace",
    )
    salida = (resultado.stdout or "") + (resultado.stderr or "")
    lineas = [linea for linea in salida.splitlines() if linea.strip()]
    return resultado.returncode == 0, "\n".join(lineas[-12:])
