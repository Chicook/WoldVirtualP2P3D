"""Registro y verificación de la deuda técnica del taller (.dev).

Parte Python del subsistema de reducción de deuda (.dev/DeudaCS en C# +
este módulo). Cada ítem del registro mapea a una entrada de los issues de
GitHub (#177 DQ-x, #186 DT-x, review del PR #174) y tiene una comprobación
ejecutable. Dos clases de ítems:

- **gate**: comprobación binaria; pasa -> CERRADA, falla -> ABIERTA.
- **medida**: siempre ABIERTA con valor medido; son tendencias (conteos de
  ruff, marcadores, hallazgos C#) para atacar por tandas y ver progreso.

Nada aquí tapa deuda: una medida que empeora se ve en el informe, no se
promedia. El informe lo consume `gestor_entorno.py deuda` y verificar.ps1.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .rutas import (
    DEV_DIR,
    DEV_PYTEST_INI,
    PYTEST_CACHE_DIR,
    REPO_ROOT,
    TLLDCD_SRC,
    VENV_PYTHON,
)

VERIFICAR_PS1 = DEV_DIR / "verificar.ps1"
REPORTE_CS = DEV_DIR / "deuda_reporte_cs.json"
VERSION_JSON = TLLDCD_SRC / "VERSION.json"
PCK_REAL = TLLDCD_SRC / "VSC#" / "wvp3d.pck"
GUARD_RETIRADO = TLLDCD_SRC / "tests" / "STM_test3" / "test_session_loader_retirado.py"
SESSION_BORRADO = TLLDCD_SRC / "STM_HRTS" / "STM_DEF" / "utils" / "session.py"
TEST_STM_DEF = TLLDCD_SRC / "tests" / "STM_test3" / "test_stm_def.py"

CERRADA = "CERRADA"
ABIERTA = "ABIERTA"


@dataclass
class ItemDeuda:
    id: str
    issue: str
    titulo: str
    clase: str  # "gate" | "medida"
    comprobacion: Callable[[], str]  # devuelve detalle legible
    estado: str = ABIERTA
    detalle: str = ""


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _texto(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# --- comprobaciones gate ------------------------------------------------------


def _gate_dq7() -> str:
    """DQ-7 (#177): la suite corre con el cache provider por defecto.

    Dos condiciones: verificar.ps1 ya no inyecta el workaround
    ``-p no:cacheprovider``, y una sonda real (collect con cache_dir
    absoluto) no dispara el escape de caché de pytest 9.
    """
    if "no:cacheprovider" in _texto(VERIFICAR_PS1):
        return "verificar.ps1 sigue inyectando -p no:cacheprovider"
    sonda = TLLDCD_SRC / "tests" / "STM_test3"
    cmd = [
        str(VENV_PYTHON), "-m", "pytest", "-c", str(DEV_PYTEST_INI),
        "-o", f"cache_dir={PYTEST_CACHE_DIR}",
        str(sonda), "--collect-only", "-q",
    ]
    env = dict(os.environ)
    env["TMP"] = str(DEV_DIR / "_tmp_tests")
    env["TEMP"] = str(DEV_DIR / "_tmp_tests")
    try:
        r = subprocess.run(
            cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=180,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return "sonda agotó 180 s"
    salida = (r.stdout or "") + (r.stderr or "")
    if "is not allowed to escape the cache directory" in salida:
        return "DQ-7 PRESENTE: 'cache/lastfailed' escapa del cache_dir"
    if r.returncode not in (0, 5):
        return f"sonda pytest exit {r.returncode}"
    return "provider por defecto activo, sin workaround, sin escape de caché"


def _gate_dq8() -> str:
    """DQ-8 (#177): el sincronizador red_neuronal está cableado al verificador."""
    texto = _texto(VERIFICAR_PS1)
    if "sincronizar_red_neuronal" not in texto:
        return "sincronizar_red_neuronal no aparece en verificar.ps1"
    if "red_neuronal deriva" not in texto:
        return "verificar.ps1 invoca el sincronizador pero no propaga su fallo"
    return "sincronizador cableado como puerta bloqueante en verificar.ps1"


def _gate_dt06() -> str:
    """DT-06 (#186): cobertura STM_DEF sin incrustar la muestra en el repo."""
    if SESSION_BORRADO.exists():
        return f"la muestra sigue en la punta: {SESSION_BORRADO}"
    if not GUARD_RETIRADO.exists():
        return f"falta el guard permanente: {GUARD_RETIRADO.name}"
    if not TEST_STM_DEF.exists():
        return "test_stm_def.py ausente (¿cuarentena de Defender?)"
    texto = _texto(TEST_STM_DEF)
    if "_muestra_historica" not in texto:
        return "test_stm_def.py ya no recupera la muestra del historial"
    for literal in ("apiKey=freekey", "eth_getTransactionByHash"):
        if literal in texto:
            return f"test_stm_def.py incrusta un literal del dropper: {literal}"
    return "guard 3/3 + muestra recuperada del historial, sin literales del dropper"


# --- comprobaciones medida -----------------------------------------------------


def _medida_dq3() -> str:
    """DQ-3 (#177): VERSION.json declara un PCK que no coincide con el artefacto."""
    if not PCK_REAL.exists():
        return f"PCK real no colocado en {PCK_REAL}"
    try:
        declarado = json.loads(_texto(VERSION_JSON))["pck_sha256"]
    except (ValueError, KeyError):
        return "VERSION.json sin pck_sha256 legible"
    real = _sha256(PCK_REAL)
    if declarado == real:
        return "declaración y artefacto coinciden"
    return (f"declarado {declarado[:12]}… vs real {real[:12]}… "
            f"({PCK_REAL.stat().st_size} B) — decisión del propietario pendiente")


def _medida_dq9() -> str:
    """DQ-9 (#177): inventario ruff F (F403/F405 prioritarios)."""
    cmd = [str(VENV_PYTHON), "-m", "ruff", "check", str(TLLDCD_SRC),
           "--select", "F", "--statistics", "--exit-zero",
           "--cache-dir", str(DEV_DIR / ".ruff_cache")]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return "ruff agotó 180 s"
    if r.returncode != 0 or "No module named ruff" in (r.stderr or ""):
        return f"ruff no disponible (exit {r.returncode}): {(r.stderr or '').strip()[:120]}"
    conteos = {codigo: int(n) for n, codigo in re.findall(r"(\d+)\s+(F\d+)\b", r.stdout)}
    if not conteos:
        return "sin hallazgos F"
    prio = {k: conteos[k] for k in ("F403", "F405") if k in conteos}
    return f"total {sum(map(int, conteos.values()))} | prioridad F403/F405: {prio} | {conteos}"


def _medida_cs() -> str:
    """Review PR #174 (P1#2): async void sin try/catch y catches vacíos C#."""
    if not REPORTE_CS.exists():
        return "informe DeudaCS ausente; ejecuta dotnet run en .dev/DeudaCS"
    try:
        informe = json.loads(_texto(REPORTE_CS))
        totales = informe["totales"]
    except (ValueError, KeyError):
        return "informe DeudaCS ilegible"
    return (f"{informe['archivos_cs']} .cs | async_void_sin_try={totales['async_void_sin_try']} "
            f"catch_vacio={totales['catch_vacio']} marcadores={totales['marcadores']}")


def _medida_marcadores_py() -> str:
    """Marcadores TODO/FIXME/HACK en el árbol Python del taller."""
    rx = re.compile(r"\b(TODO|FIXME|HACK)\b")
    propio = Path(__file__).resolve()
    total = 0
    for ruta in TLLDCD_SRC.rglob("*.py"):
        if ruta.resolve() == propio:
            continue  # este módulo nombra los patrones en su propio docstring
        if any(p in ("venv", "__pycache__") for p in ruta.parts):
            continue
        try:
            total += len(rx.findall(ruta.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    return f"{total} marcadores en {TLLDCD_SRC}"


def construir_registro() -> List[ItemDeuda]:
    return [
        ItemDeuda("DQ-7", "#177", "cache provider por defecto (sin -p no:cacheprovider)", "gate", _gate_dq7),
        ItemDeuda("DQ-8", "#177", "sincronizador red_neuronal cableado al verificador", "gate", _gate_dq8),
        ItemDeuda("DT-06", "#186", "cobertura STM_DEF sin incrustar la muestra", "gate", _gate_dt06),
        ItemDeuda("DQ-3", "#177", "VERSION.json vs PCK real 2.9.6", "medida", _medida_dq3),
        ItemDeuda("DQ-9", "#177", "inventario ruff F (F403/F405 prioridad)", "medida", _medida_dq9),
        ItemDeuda("CS-PR174", "PR#174", "async void sin try/catch + catches vacíos (C#)", "medida", _medida_cs),
        ItemDeuda("MARC-PY", "taller", "marcadores TODO/FIXME/HACK en src Python", "medida", _medida_marcadores_py),
    ]


def verificar_todo() -> Dict[str, Any]:
    items = construir_registro()
    for item in items:
        try:
            item.detalle = item.comprobacion()
            if item.clase == "gate":
                item.estado = CERRADA if item.detalle.startswith(
                    ("provider por defecto", "sincronizador cableado", "guard 3/3")
                ) else ABIERTA
        except Exception as err:  # una medida rota no tumba el informe
            item.detalle = f"excepción en comprobación: {err}"
            item.estado = ABIERTA
    return {
        "fecha_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "items": [
            {"id": i.id, "issue": i.issue, "titulo": i.titulo, "clase": i.clase,
             "estado": i.estado, "detalle": i.detalle}
            for i in items
        ],
        "resumen": {
            "cerradas": sum(1 for i in items if i.estado == CERRADA),
            "abiertas": sum(1 for i in items if i.estado == ABIERTA),
        },
    }


def informe() -> str:
    """Tabla markdown del estado de la deuda (para gestor/verificar/logs)."""
    r = verificar_todo()
    lineas = [
        f"## Deuda técnica — {r['fecha_utc']} — "
        f"{r['resumen']['cerradas']} cerradas / {r['resumen']['abiertas']} abiertas",
        "",
        "| id | issue | clase | estado | detalle |",
        "|---|---|---|---|---|",
    ]
    for i in r["items"]:
        lineas.append(f"| {i['id']} | {i['issue']} | {i['clase']} | {i['estado']} | {i['detalle']} |")
    return "\n".join(lineas)
