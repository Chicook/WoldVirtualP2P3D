"""Fachada CLI compatible para el paquete modular ``.dev/conflictos``.

La implementación vive en módulos pequeños y los contratos públicos se
reexportan aquí para conservar imports existentes mientras dura la migración.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Dict, Sequence

from modulos.conflictos.git_merge import simular_merge
from modulos.conflictos.markers import detectar_marcadores_conflicto
from modulos.conflictos.log_parser import analizar_salida_verificacion
from modulos.conflictos.orchestrator import diagnosticar


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simula conflictos Git y analiza logs de build/tests.")
    parser.add_argument("base", help="rama/commit que recibirá los cambios")
    parser.add_argument("head", help="rama/commit propuesto")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--log", action="append", default=[], metavar="NOMBRE=RUTA",
                        help="log de CI/build/test para analizar (repetible)")
    args = parser.parse_args(argv)
    salidas: Dict[str, str] = {}
    for especificacion in args.log:
        if "=" not in especificacion:
            parser.error("--log debe tener formato NOMBRE=RUTA")
        nombre, nombre_ruta = especificacion.split("=", 1)
        ruta = Path(nombre_ruta).resolve()
        try:
            if not nombre.strip() or ruta.stat().st_size > 4 * 1024 * 1024:
                parser.error("nombre de log vacío o archivo mayor de 4 MiB")
            salidas[nombre.strip()] = ruta.read_text(encoding="utf-8", errors="replace")
        except OSError:
            parser.error("no se pudo leer uno de los logs indicados")
    try:
        resultado = diagnosticar(args.repo, args.base, args.head, salidas)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"bloquea": True, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 1 if resultado["bloquea"] else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "simular_merge", "detectar_marcadores_conflicto", "analizar_salida_verificacion",
    "diagnosticar", "main",
]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simula conflictos Git y analiza logs de build/tests.")
    parser.add_argument("base", help="rama/commit que recibirá los cambios")
    parser.add_argument("head", help="rama/commit propuesto")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--log", action="append", default=[], metavar="NOMBRE=RUTA",
                        help="log de CI/build/test para analizar (repetible)")
    args = parser.parse_args(argv)
    salidas: Dict[str, str] = {}
    for especificacion in args.log:
        if "=" not in especificacion:
            parser.error("--log debe tener formato NOMBRE=RUTA")
        nombre, nombre_ruta = especificacion.split("=", 1)
        ruta = Path(nombre_ruta).resolve()
        try:
            if not nombre.strip() or ruta.stat().st_size > 4 * 1024 * 1024:
                parser.error("nombre de log vacío o archivo mayor de 4 MiB")
            salidas[nombre.strip()] = ruta.read_text(encoding="utf-8", errors="replace")
        except OSError:
            parser.error("no se pudo leer uno de los logs indicados")
    try:
        resultado = diagnosticar(args.repo, args.base, args.head, salidas)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"bloquea": True, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 1 if resultado["bloquea"] else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "simular_merge", "detectar_marcadores_conflicto", "analizar_salida_verificacion",
    "diagnosticar", "main",
]
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

_EXTENSIONES_TEXTO = frozenset({
    ".cs", ".gd", ".py", ".pyw", ".js", ".ts", ".json", ".yml", ".yaml",
    ".toml", ".ini", ".txt", ".md", ".bat", ".cmd", ".ps1", ".sh", ".xml",
})
_DIRECTORIOS_OMITIDOS = frozenset({
    ".git", "venv", ".python", "tmp", "node_modules", "bin", "obj", "build",
    "dist", "target", "runtime", "__pycache__", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", "CopiaDeReferencia",
})
_MARCADORES = re.compile(r"^(?:<{7}(?:\s|$)|={7}(?:\s|$)|>{7}(?:\s|$))")
_CS = re.compile(r"^(?P<path>.+?)\((?P<line>\d+),(?P<column>\d+)\):\s*(?P<level>error|warning)\s+(?P<code>CS\d+)\s*:\s*(?P<message>.*)$", re.IGNORECASE)
_CS_BARE = re.compile(r"^(?P<level>error|warning)\s+(?P<code>CS\d+)\s*:\s*(?P<message>.*)$", re.IGNORECASE)
_MSBUILD = re.compile(r"^(?P<level>error|warning)\s+(?P<code>MSB\d+)\s*:\s*(?P<message>.*)$", re.IGNORECASE)
_PYTEST_FAILED = re.compile(r"^FAILED\s+(?P<test>\S+)", re.IGNORECASE)
_PYTEST_ERROR = re.compile(r"^ERROR\s+(?P<test>\S+)", re.IGNORECASE)
_PYTEST_SUMMARY = re.compile(r"(?P<count>\d+)\s+failed\b", re.IGNORECASE)
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(token|password|secret|api[_-]?key|access[_-]?key)\b(\s*[=:]\s*)[^\s,;]+"
)
_TOKEN_VALUE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{16,})\b")


def _git(repo: Path, args: Sequence[str], *, timeout: float = 20.0,
         env: Mapping[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False, timeout=timeout, env=env,
    )


def _resolver_commit(repo: Path, ref: str) -> str:
    if not ref or len(ref) > 256 or ref.startswith("-") or "\x00" in ref:
        raise ValueError("referencia Git inválida")
    p = _git(repo, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
    commit = p.stdout.strip()
    if p.returncode != 0 or not re.fullmatch(r"[0-9a-fA-F]{40,64}", commit):
        raise ValueError("referencia Git inexistente o no resoluble a commit")
    return commit.lower()


def _nombres_diff(repo: Path, base: str, tip: str) -> set[str]:
    p = _git(repo, ["diff", "--name-only", "--no-renames", "-z", base, tip])
    if p.returncode != 0:
        raise RuntimeError("no se pudieron listar las rutas del diff")
    return {item for item in p.stdout.split("\x00") if item}


def simular_merge(repo: Path, base: str, head: str, *, timeout: float = 180.0) -> Dict[str, Any]:
    """Simula ``base <- head`` sin checkout, merge ni escritura en refs.

    El resultado distingue rutas en conflicto de rutas tocadas por ambos lados
    que Git combina automáticamente y que requieren revisión semántica.
    """
    repo = Path(repo).resolve()
    root = _git(repo, ["rev-parse", "--show-toplevel"])
    if root.returncode != 0:
        raise ValueError("la ruta no está dentro de un repositorio Git")
    repo = Path(root.stdout.strip()).resolve()
    base_sha, head_sha = _resolver_commit(repo, base), _resolver_commit(repo, head)
    if base_sha == head_sha:
        return {
            "estado": "sin_cambios", "base_sha": base_sha, "head_sha": head_sha,
            "merge_base": base_sha, "conflictos": [], "solapamientos": [],
            "revision_semantica": [],
        }

    mb = _git(repo, ["merge-base", base_sha, head_sha], timeout=timeout)
    if mb.returncode != 0:
        return {
            "estado": "historias_sin_ancestro_comun", "base_sha": base_sha,
            "head_sha": head_sha, "merge_base": None, "conflictos": [],
            "solapamientos": [], "revision_semantica": [],
        }
    merge_base = mb.stdout.strip()
    cambios_base = _nombres_diff(repo, merge_base, base_sha)
    cambios_head = _nombres_diff(repo, merge_base, head_sha)
    solapamientos = sorted(cambios_base & cambios_head)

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
        driver_overrides = [item.strip() for item in drivers.stdout.splitlines() if item.strip()]
        atributos = ["-c", f"core.attributesFile={empty_attributes}"]
        for clave in driver_overrides:
            atributos.extend(["-c", f"{clave}="])
        p = _git(repo, [*atributos, "merge-tree", "--write-tree", "--messages", "-z",
                        base_sha, head_sha], timeout=timeout, env=env)
        if p.returncode not in (0, 1):
            raise RuntimeError("git merge-tree no pudo completar la simulación")
        # Con -z, las entradas de índice no fusionadas preceden al separador
        # vacío y llevan stage 1/2/3. No se parsean mensajes dependientes del idioma.
        campos = p.stdout.split("\x00")
        for campo in campos[1:]:
            if not campo:
                break
            if "\t" not in campo:
                continue
            metadatos, ruta = campo.split("\t", 1)
            stage = metadatos.rsplit(" ", 1)[-1]
            if stage in {"1", "2", "3"}:
                conflictos.append(ruta)

    conflictos = sorted(set(conflictos))
    estado = "conflictos" if p.returncode == 1 and conflictos else "limpio"
    if p.returncode == 1 and not conflictos:
        estado = "resultado_ambiguo"
    return {
        "estado": estado,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "merge_base": merge_base,
        "conflictos": conflictos,
        "solapamientos": solapamientos,
        "revision_semantica": sorted(set(solapamientos) - set(conflictos)),
    }


def detectar_marcadores_conflicto(
    repo: Path, *, max_ficheros: int = 100_000, max_bytes_fichero: int = 2 * 1024 * 1024,
    max_bytes_total: int = 256 * 1024 * 1024,
) -> Dict[str, Any]:
    """Busca marcadores de merge sin resolver en archivos de texto del checkout."""
    repo = Path(repo).resolve()
    p = _git(repo, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    if p.returncode != 0:
        return {"hallazgos": [], "incompleto": True, "error": "no_se_pudieron_listar_archivos"}
    archivos = [x for x in p.stdout.split("\x00") if x]
    hallazgos: List[Dict[str, Any]] = []
    incompleto = len(archivos) > max_ficheros
    bytes_leidos = 0
    for relativa in archivos[:max_ficheros]:
        ruta = (repo / relativa).resolve()
        if repo not in ruta.parents or ruta.suffix.lower() not in _EXTENSIONES_TEXTO:
            continue
        if any(parte in _DIRECTORIOS_OMITIDOS for parte in Path(relativa).parts):
            continue
        try:
            if ruta.is_symlink() or not ruta.is_file():
                continue
            tamano = ruta.stat().st_size
            if tamano > max_bytes_fichero:
                continue
            if bytes_leidos + tamano > max_bytes_total:
                incompleto = True
                break
            bytes_leidos += tamano
            with ruta.open("rb") as archivo:
                for numero, raw in enumerate(archivo, start=1):
                    try:
                        linea = raw.decode("utf-8", errors="strict").rstrip("\r\n")
                    except UnicodeDecodeError:
                        break  # binario/texto no UTF-8: no se interpreta
                    if _MARCADORES.match(linea):
                        marcador = linea[:7]
                        hallazgos.append({"ruta": relativa, "linea": numero, "marcador": marcador})
        except OSError:
            incompleto = True
    return {"hallazgos": hallazgos, "incompleto": incompleto}


def _redactar(linea: str, max_chars: int = 600) -> str:
    texto = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", linea)
    texto = _TOKEN_VALUE.sub("[REDACTED]", texto)
    texto = re.sub(r"(?i)(https?://)[^/@\s:]+:[^/@\s]+@", r"\1[REDACTED]@", texto)
    return texto[:max_chars]


def analizar_salida_verificacion(salida: str, *, fuente: str = "") -> Dict[str, Any]:
    """Extrae errores/warnings habituales de C#, MSBuild, pytest y Git.

    Conserva fragmentos breves útiles para depurar, después de redactar tokens
    y asignaciones de secretos comunes. No interpreta ni ejecuta el log.
    """
    hallazgos: List[Dict[str, Any]] = []
    vistos: set[Tuple[str, str, str]] = set()
    for numero, linea in enumerate(salida.splitlines(), start=1):
        stripped = linea.strip()
        match = _CS.match(stripped) or _CS_BARE.match(stripped) or _MSBUILD.match(stripped)
        if match:
            nivel = match.group("level").lower()
            codigo = match.group("code").upper()
            ruta = match.groupdict().get("path") or ""
            clave = (codigo, ruta, str(match.groupdict().get("line") or numero))
            if clave not in vistos:
                vistos.add(clave)
                hallazgos.append({
                    "severidad": nivel, "codigo": codigo, "ruta": ruta,
                    "linea": int(match.groupdict().get("line") or numero),
                    "detalle": _redactar(match.groupdict().get("message", "")),
                    "fuente": fuente,
                })
            continue
        match_test = _PYTEST_FAILED.match(stripped) or _PYTEST_ERROR.match(stripped)
        if match_test:
            codigo = "PYTEST_FAILED" if stripped.startswith("FAILED") else "PYTEST_ERROR"
            test = match_test.group("test")
            clave = (codigo, test, "")
            if clave not in vistos:
                vistos.add(clave)
                hallazgos.append({"severidad": "error", "codigo": codigo,
                                  "ruta": test, "linea": numero,
                                  "detalle": _redactar(stripped), "fuente": fuente})
            continue
        if re.search(r"\bfatal:\s", stripped, re.IGNORECASE):
            hallazgos.append({"severidad": "error", "codigo": "GIT_FATAL", "ruta": "",
                              "linea": numero, "detalle": _redactar(stripped), "fuente": fuente})
    resumen_fallidos = sum(int(m.group("count")) for m in _PYTEST_SUMMARY.finditer(salida))
    if resumen_fallidos and not any(h["codigo"] in {"PYTEST_FAILED", "PYTEST_ERROR"} for h in hallazgos):
        hallazgos.append({"severidad": "error", "codigo": "PYTEST_SUMMARY_FAILED",
                          "ruta": "", "linea": 0,
                          "detalle": f"pytest reporta {resumen_fallidos} fallo(s)", "fuente": fuente})
    return {
        "errores": sum(h["severidad"] == "error" for h in hallazgos),
        "advertencias": sum(h["severidad"] == "warning" for h in hallazgos),
        "hallazgos": hallazgos,
    }


def diagnosticar(repo: Path, base: str, head: str,
                 salidas: Mapping[str, str] | None = None) -> Dict[str, Any]:
    """Une simulación Git, solapamientos, marcadores locales y logs de checks."""
    merge = simular_merge(repo, base, head)
    marcadores = detectar_marcadores_conflicto(repo)
    checks = {
        nombre: analizar_salida_verificacion(texto, fuente=nombre)
        for nombre, texto in (salidas or {}).items()
    }
    total_errores = sum(resultado["errores"] for resultado in checks.values())
    bloquea = bool(merge["conflictos"] or merge["estado"] in {"resultado_ambiguo", "historias_sin_ancestro_comun"}
                   or marcadores["hallazgos"] or marcadores["incompleto"] or total_errores)
    return {
        "bloquea": bloquea,
        "merge": merge,
        "marcadores_checkout": marcadores,
        "checks": checks,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simula conflictos Git y analiza logs de build/tests.")
    parser.add_argument("base", help="rama/commit que recibirá los cambios")
    parser.add_argument("head", help="rama/commit propuesto")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--log", action="append", default=[], metavar="NOMBRE=RUTA",
                        help="log de CI/build/test para analizar (repetible)")
    args = parser.parse_args(argv)
    salidas: Dict[str, str] = {}
    for especificacion in args.log:
        if "=" not in especificacion:
            parser.error("--log debe tener formato NOMBRE=RUTA")
        nombre, nombre_ruta = especificacion.split("=", 1)
        ruta = Path(nombre_ruta).resolve()
        try:
            if not nombre.strip() or ruta.stat().st_size > 4 * 1024 * 1024:
                parser.error("nombre de log vacío o archivo mayor de 4 MiB")
            salidas[nombre.strip()] = ruta.read_text(encoding="utf-8", errors="replace")
        except OSError:
            parser.error("no se pudo leer uno de los logs indicados")
    try:
        resultado = diagnosticar(args.repo, args.base, args.head, salidas)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"bloquea": True, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 1 if resultado["bloquea"] else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "simular_merge", "detectar_marcadores_conflicto", "analizar_salida_verificacion",
    "diagnosticar", "main",
]
