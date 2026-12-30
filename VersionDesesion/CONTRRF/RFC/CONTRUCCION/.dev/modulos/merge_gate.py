"""Gate de merge: seguridad del árbol resultante (R1/R5).

Comprueba un árbol de trabajo (o el resultado de un merge) antes de fusionar:
  - no existe ``STM_DEF/utils/session.py`` (loader remoto retirado);
  - ningún módulo importa ``utils.session``;
  - ``opencode/init`` coincide con un hash revisado;
  - el PCK del árbol coincide con ``VERSION.json`` cuando ambos existen.

No modifica nada: solo informa y devuelve código de salida.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
from typing import Dict, List

from .rutas import REPO_ROOT

HASHES_INIT_PERMITIDOS = {
    "c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528",
}

SESSION_SUFFIX = "STM_HRTS/STM_DEF/utils/session.py"
INIT_SUFFIX = "STM_HRTS/opencode/init"
EXCLUIDOS = {".git", ".dev/build", ".dev/venv", ".dev/.python", ".dev/tmp",
             "__pycache__", "node_modules", "bin", "obj", "Actualizaciones"}


def _ignorada(parte: str) -> bool:
    return parte in {".git", "__pycache__", "node_modules", "bin", "obj", "Actualizaciones", "_tmp_tests", "tmp"}


def _recorrer(base: Path):
    for raiz, dirs, archivos in os.walk(base):
        dirs[:] = [d for d in dirs if not _ignorada(d)]
        ruta = Path(raiz)
        rel = ruta.relative_to(base).as_posix()
        if any(rel == patron or rel.startswith(patron + "/") for patron in
               (".dev/build", ".dev/venv", ".dev/.python", ".dev/tmp")):
            continue
        for nombre in archivos:
            yield ruta / nombre


def _sha256(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def _imports(archivo: Path) -> List[str]:
    try:
        arbol = ast.parse(archivo.read_text(encoding="utf-8-sig", errors="replace"))
    except SyntaxError:
        return []
    nombres: List[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            base = nodo.module or ""
            nombres.extend(
                f"{base}.{alias.name}" if base else alias.name for alias in nodo.names
            )
    return nombres


def revisar_arbol(raiz: Path | str | None = None) -> Dict[str, object]:
    """Devuelve el informe de seguridad del árbol indicado."""
    base = Path(raiz) if raiz else REPO_ROOT
    errores: List[str] = []
    init_encontrados: List[str] = []

    if not base.is_dir():
        return {"ok": False, "raiz": str(base), "errores": ["la raíz no existe"]}

    # En un checkout completo se revisa el arbol vivo, no los historicos.
    scan = base
    candidato = base / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / "TLLDCD" / "src"
    if candidato.is_dir():
        scan = candidato

    for archivo in _recorrer(scan):
        if archivo.name != "session.py":
            continue
        if archivo.as_posix().endswith(SESSION_SUFFIX) or (
            archivo.parent.name == "utils" and "STM_DEF" in archivo.parts
        ):
            errores.append(f"loader remoto presente: {archivo}")

    for archivo in _recorrer(scan):
        if archivo.suffix != ".py":
            continue
        if "__pycache__" in archivo.parts:
            continue
        for modulo in _imports(archivo):
            if modulo == "session" or modulo.endswith(".session"):
                errores.append(f"import al loader retirado en {archivo}: {modulo}")

    for archivo in _recorrer(scan):
        if archivo.name != "init":
            continue
        partes = archivo.as_posix()
        if not partes.endswith(INIT_SUFFIX):
            continue
        init_encontrados.append(str(archivo))
        digest = _sha256(archivo)
        if digest not in HASHES_INIT_PERMITIDOS:
            errores.append(f"opencode/init con hash no revisado: {archivo} ({digest})")

    aviso_pck = ""
    version = scan / "VERSION.json"
    pck = scan / "VSC#" / "wvp3d.pck"
    if version.is_file() and pck.is_file():
        datos = json.loads(version.read_text(encoding="utf-8"))
        declarado = str(datos.get("pck_sha256", "")).lower()
        real = _sha256(pck)
        if declarado != real:
            aviso_pck = f"PCK no coincide con VERSION.json ({real} != {declarado})"
            errores.append(aviso_pck)

    return {
        "ok": not errores,
        "raiz": str(base),
        "errores": errores,
        "init_revisados": init_encontrados,
        "pck": str(pck) if pck.is_file() else "",
    }


def formatear(informe: Dict[str, object]) -> str:
    lineas = [f"Árbol: {informe['raiz']}"]
    if informe["ok"]:
        lineas.append("Sin loader remoto, init revisado y PCK coherente (si aplica).")
    else:
        lineas.append("Bloqueos de merge:")
        lineas.extend(f"  - {error}" for error in informe["errores"])
    return "\n".join(lineas)
