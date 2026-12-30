"""Parser neutral de diagnósticos de build y pruebas con redacción central."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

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
_URL_CREDENTIALS = re.compile(r"(?i)(https?://)[^/@\s:]+:[^/@\s]+@")
_WINDOWS_PATH = re.compile(r"(?i)(?:[A-Z]:\\|\\\\)[^\s:]+(?:\\[^\s:]+)*")
_UNIX_PATH = re.compile(r"(?<!\S)/(?:[^\s/:]+/)*[^\s:]+")
_WINDOWS_PREFIX = re.compile(r"(?i)^[A-Z]:\\")
_UNC_PREFIX = re.compile(r"^\\\\")


def redactar(linea: str, max_chars: int = 600) -> str:
    texto = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", linea)
    texto = _TOKEN_VALUE.sub("[REDACTED]", texto)
    texto = _URL_CREDENTIALS.sub(r"\1[REDACTED]@", texto)
    texto = _WINDOWS_PATH.sub("[PATH]", texto)
    texto = _UNIX_PATH.sub("[PATH]", texto)
    return texto[:max_chars]


def _normalizar_ruta(linea: str) -> str:
    ruta = linea.replace("\\", "/")
    ruta = re.sub(r"^[A-Za-z]:", "", ruta)
    ruta = re.sub(r"^/(?:Users|home|runner|a|tmp)/[^/]+", "[ROOT]", ruta, flags=re.IGNORECASE)
    if _WINDOWS_PREFIX.match(linea) or _UNC_PREFIX.match(linea):
        ruta = "[ROOT]/" + ruta.lstrip("/")
    return ruta


def analizar_salida_verificacion(salida: str, *, fuente: str = "") -> Dict[str, Any]:
    hallazgos: List[Dict[str, Any]] = []
    vistos: set[Tuple[str, str, str]] = set()
    for numero, linea in enumerate(salida.splitlines(), start=1):
        stripped = linea.strip()
        match = _CS.match(stripped) or _CS_BARE.match(stripped) or _MSBUILD.match(stripped)
        if match:
            nivel, codigo = match.group("level").lower(), match.group("code").upper()
            ruta = _normalizar_ruta(match.groupdict().get("path") or "")
            clave = (codigo, ruta, str(match.groupdict().get("line") or numero))
            if clave not in vistos:
                vistos.add(clave)
                hallazgos.append({"severidad": nivel, "codigo": codigo, "ruta": ruta,
                                  "linea": int(match.groupdict().get("line") or numero),
                                  "detalle": redactar(match.groupdict().get("message", "")),
                                  "fuente": redactar(fuente, 120)})
            continue
        match_test = _PYTEST_FAILED.match(stripped) or _PYTEST_ERROR.match(stripped)
        if match_test:
            codigo = "PYTEST_FAILED" if stripped.upper().startswith("FAILED") else "PYTEST_ERROR"
            test = match_test.group("test")
            clave = (codigo, test, "")
            if clave not in vistos:
                vistos.add(clave)
                hallazgos.append({"severidad": "error", "codigo": codigo,
                                  "ruta": test, "linea": numero,
                                  "detalle": redactar(stripped), "fuente": redactar(fuente, 120)})
            continue
        if re.search(r"\bfatal:\s", stripped, re.IGNORECASE):
            hallazgos.append({"severidad": "error", "codigo": "GIT_FATAL", "ruta": "",
                              "linea": numero, "detalle": redactar(stripped), "fuente": redactar(fuente, 120)})
    resumen = sum(int(match.group("count")) for match in _PYTEST_SUMMARY.finditer(salida))
    if resumen and not any(h["codigo"] in {"PYTEST_FAILED", "PYTEST_ERROR"} for h in hallazgos):
        hallazgos.append({"severidad": "error", "codigo": "PYTEST_SUMMARY_FAILED",
                          "ruta": "", "linea": 0,
                          "detalle": f"pytest reporta {resumen} fallo(s)", "fuente": redactar(fuente, 120)})
    return {"errores": sum(h["severidad"] == "error" for h in hallazgos),
            "advertencias": sum(h["severidad"] == "warning" for h in hallazgos),
            "hallazgos": hallazgos}


__all__ = ["analizar_salida_verificacion", "redactar"]
