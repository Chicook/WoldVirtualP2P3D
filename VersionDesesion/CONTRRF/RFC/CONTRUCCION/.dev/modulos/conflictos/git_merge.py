"""Simulación Git aislada, estrictamente de solo lectura sobre el repositorio."""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence


def _git(repo: Path, args: Sequence[str], *, timeout: float = 20.0,
         env: Mapping[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    origen = os.environ if env is None else env
    entorno = {clave: valor for clave, valor in origen.items() if not clave.upper().startswith("GIT_")}
    for clave in ("GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                  "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"):
        if env is not None and clave in env:
            entorno[clave] = env[clave]
    entorno["GIT_CONFIG_NOSYSTEM"] = "1"
    entorno["GIT_CONFIG_GLOBAL"] = os.devnull
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False, timeout=timeout, env=entorno,
    )


def _resolver_commit(repo: Path, ref: str) -> str:
    if not ref or len(ref) > 256 or ref.startswith("-") or "\x00" in ref:
        raise ValueError("referencia Git inválida")
    proceso = _git(repo, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
    commit = proceso.stdout.strip()
    if proceso.returncode != 0 or not re.fullmatch(r"[0-9a-fA-F]{40,64}", commit):
        raise ValueError("referencia Git inexistente o no resoluble a commit")
    return commit.lower()


def _nombres_diff(repo: Path, base: str, tip: str) -> set[str]:
    proceso = _git(repo, ["diff", "--name-only", "--no-renames", "-z", base, tip])
    if proceso.returncode != 0:
        raise RuntimeError("no se pudieron listar las rutas del diff")
    return {item for item in proceso.stdout.split("\x00") if item}


def simular_merge(repo: Path, base: str, head: str, *, timeout: float = 180.0) -> Dict[str, Any]:
    """Simula ``base <- head`` sin checkout, merge ni modificación de refs."""
    repo = Path(repo).resolve()
    root = _git(repo, ["rev-parse", "--show-toplevel"])
    if root.returncode != 0:
        raise ValueError("la ruta no está dentro de un repositorio Git")
    repo = Path(root.stdout.strip()).resolve()
    base_sha, head_sha = _resolver_commit(repo, base), _resolver_commit(repo, head)
    if base_sha == head_sha:
        return {"estado": "sin_cambios", "base_sha": base_sha, "head_sha": head_sha,
                "merge_base": base_sha, "conflictos": [], "solapamientos": [],
                "revision_semantica": []}

    mb = _git(repo, ["merge-base", base_sha, head_sha], timeout=timeout)
    if mb.returncode != 0:
        return {"estado": "historias_sin_ancestro_comun", "base_sha": base_sha,
                "head_sha": head_sha, "merge_base": None, "conflictos": [],
                "solapamientos": [], "revision_semantica": []}
    merge_base = mb.stdout.strip()
    solapamientos = sorted(_nombres_diff(repo, merge_base, base_sha)
                           & _nombres_diff(repo, merge_base, head_sha))

    obj = _git(repo, ["rev-parse", "--path-format=absolute", "--git-path", "objects"])
    if obj.returncode != 0:
        raise RuntimeError("no se pudo localizar el almacén de objetos Git")
    original_objects = Path(obj.stdout.strip()).resolve()
    env = os.environ.copy()
    conflictos: List[str] = []
    with tempfile.TemporaryDirectory(prefix=".merge-audit-", dir=repo) as temporal:
        temp_objects = Path(temporal) / "objects"
        temp_objects.mkdir()
        empty_config = Path(temporal) / "empty.gitconfig"
        empty_config.write_text("", encoding="utf-8")
        empty_attributes = Path(temporal) / "empty.attributes"
        empty_attributes.write_text("", encoding="utf-8")
        env["GIT_OBJECT_DIRECTORY"] = str(temp_objects)
        env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(original_objects)
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = str(empty_config)
        drivers = _git(repo, ["config", "--local", "--name-only", "--get-regexp",
                              r"^merge\..*\.driver$"])
        atributos = ["-c", f"core.attributesFile={empty_attributes}"]
        for clave in drivers.stdout.splitlines():
            if clave.strip():
                atributos.extend(["-c", f"{clave.strip()}="])
        proceso = _git(repo, [*atributos, "merge-tree", "--write-tree", "--messages", "-z",
                              base_sha, head_sha], timeout=timeout, env=env)
        if proceso.returncode not in (0, 1):
            raise RuntimeError("git merge-tree no pudo completar la simulación")
        campos = proceso.stdout.split("\x00")
        for campo in campos[1:]:
            if not campo:
                break
            if "\t" not in campo:
                continue
            metadatos, ruta = campo.split("\t", 1)
            if metadatos.rsplit(" ", 1)[-1] in {"1", "2", "3"}:
                conflictos.append(ruta)

    conflictos = sorted(set(conflictos))
    estado = "conflictos" if proceso.returncode == 1 and conflictos else "limpio"
    if proceso.returncode == 1 and not conflictos:
        estado = "resultado_ambiguo"
    return {"estado": estado, "base_sha": base_sha, "head_sha": head_sha,
            "merge_base": merge_base, "conflictos": conflictos,
            "solapamientos": solapamientos,
            "revision_semantica": sorted(set(solapamientos) - set(conflictos))}


__all__ = ["simular_merge"]
