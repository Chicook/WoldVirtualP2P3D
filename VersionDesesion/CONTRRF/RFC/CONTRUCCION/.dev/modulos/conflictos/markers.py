"""Escáner acotado de marcadores de conflicto en el checkout."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from .git_merge import _git

EXTENSIONES_TEXTO = frozenset({
    ".cs", ".gd", ".py", ".pyw", ".js", ".ts", ".json", ".yml", ".yaml",
    ".toml", ".ini", ".txt", ".md", ".bat", ".cmd", ".ps1", ".sh", ".xml",
})
DIRECTORIOS_OMITIDOS = frozenset({
    ".git", "venv", ".python", "tmp", "node_modules", "bin", "obj", "build",
    "dist", "target", "runtime", "__pycache__", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", "CopiaDeReferencia",
})
_MARCADORES = re.compile(r"^(?:<{7}(?:\s|$)|={7}(?:\s|$)|>{7}(?:\s|$))")


def detectar_marcadores_conflicto(
    repo: Path, *, max_ficheros: int = 100_000, max_bytes_fichero: int = 2 * 1024 * 1024,
    max_bytes_total: int = 256 * 1024 * 1024,
) -> Dict[str, Any]:
    """Busca marcadores en fuentes UTF-8, sin seguir symlinks fuera del repo."""
    repo = Path(repo).resolve()
    proceso = _git(repo, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    if proceso.returncode != 0:
        return {"hallazgos": [], "incompleto": True,
                "error": "no_se_pudieron_listar_archivos"}
    archivos = [x for x in proceso.stdout.split("\x00") if x]
    hallazgos: List[Dict[str, Any]] = []
    incompleto = len(archivos) > max_ficheros
    bytes_leidos = 0
    for relativa in archivos[:max_ficheros]:
        relativa_path = Path(relativa)
        if relativa_path.suffix.lower() not in EXTENSIONES_TEXTO:
            continue
        if any(parte in DIRECTORIOS_OMITIDOS for parte in relativa_path.parts):
            continue
        ruta = repo / relativa_path
        try:
            if ruta.is_symlink():
                continue
            resuelta = ruta.resolve()
            if repo not in resuelta.parents or not resuelta.is_file():
                continue
            tamano = resuelta.stat().st_size
            if tamano > max_bytes_fichero:
                incompleto = True
                continue
            if bytes_leidos + tamano > max_bytes_total:
                incompleto = True
                break
            bytes_leidos += tamano
            with resuelta.open("rb") as archivo:
                for numero, raw in enumerate(archivo, start=1):
                    try:
                        linea = raw.decode("utf-8", errors="strict").rstrip("\r\n")
                    except UnicodeDecodeError:
                        break
                    if _MARCADORES.match(linea):
                        hallazgos.append({"ruta": relativa, "linea": numero,
                                          "marcador": linea[:7]})
        except OSError:
            incompleto = True
    return {"hallazgos": hallazgos, "incompleto": incompleto}


__all__ = ["detectar_marcadores_conflicto"]
