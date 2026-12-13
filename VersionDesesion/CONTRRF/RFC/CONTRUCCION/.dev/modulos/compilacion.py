"""Compilación .NET confinada en ``.dev/build``.

El gestor de entorno es el único punto de entrada: crea las carpetas de
artefactos, fija las variables de ejecución del servidor y lanza ``dotnet``
con ``--artifacts-path`` para que ``obj/`` y ``bin/`` no ensucien el árbol de
fuentes ni el repositorio.

Uso desde el gestor::

    python gestor_entorno.py compilar servidor
    python gestor_entorno.py compilar tests --limpiar
    python gestor_entorno.py probar servidor
    python gestor_entorno.py estado-build
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Tuple

from .rutas import (
    BUILD_ARTIFACTS_DIR,
    BUILD_DIR,
    BUILD_RUNTIME_DIR,
    TLLDCD_SRC,
    VISOR_CSPROJ,
    localizar_dotnet,
)

VISOR_DIR = TLLDCD_SRC / "VSC#" / "Visor3Ddesarrollo"
SERVIDOR_CSPROJ = VISOR_DIR / "WoldVirtual3DP2P3D" / "Servidor" / "WoldVirtual.Servidor.csproj"
SERVIDOR_TESTS_CSPROJ = VISOR_DIR / "Servidor.Tests" / "Servidor.Tests.csproj"

OBJETIVOS = {
    "servidor": SERVIDOR_CSPROJ,
    "tests": SERVIDOR_TESTS_CSPROJ,
    "visor": VISOR_CSPROJ,
}

_MARCA_GITIGNORE = "# Generado por .dev/modulos/compilacion.py: artefactos locales.\n*\n"


def asegurar_build() -> Dict[str, str]:
    """Crea ``.dev/build`` y sus subcarpetas; idempotente."""
    for ruta in (BUILD_DIR, BUILD_ARTIFACTS_DIR, BUILD_RUNTIME_DIR,
                 BUILD_RUNTIME_DIR / "test-artifacts"):
        ruta.mkdir(parents=True, exist_ok=True)

    marca = BUILD_DIR / ".gitignore"
    if not marca.exists():
        marca.write_text(_MARCA_GITIGNORE, encoding="utf-8")

    return {
        "build": str(BUILD_DIR),
        "artefactos": str(BUILD_ARTIFACTS_DIR),
        "runtime": str(BUILD_RUNTIME_DIR),
    }


def entorno_servidor() -> Dict[str, str]:
    """Variables para ejecutar el servidor sin salir de ``.dev/build``."""
    asegurar_build()
    entorno = dict(os.environ)
    entorno.update(
        {
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
            "DOTNET_NOLOGO": "1",
            "WVP_DATA_DIR": str(BUILD_RUNTIME_DIR / "data"),
            "WVP_IPC_DIR": str(BUILD_RUNTIME_DIR / "ipc"),
            "VSTEST_ARTIFACTS_DIRECTORY": str(BUILD_RUNTIME_DIR / "test-artifacts"),
            "WVP_PORT": entorno.get("WVP_PORT", "8765"),
        }
    )
    return entorno


def _dotnet() -> str:
    encontrado = localizar_dotnet()
    return str(encontrado) if encontrado else "dotnet"


def _proyecto(objetivo: str) -> Path:
    clave = objetivo.strip().lower()
    if clave not in OBJETIVOS:
        raise ValueError(f"Objetivo desconocido: {objetivo!r}; usa {', '.join(OBJETIVOS)}")
    proyecto = OBJETIVOS[clave]
    if not proyecto.is_file():
        raise FileNotFoundError(f"No existe el proyecto: {proyecto}")
    return proyecto


def _ejecutar(argumentos: list[str], entorno: Dict[str, str],
              *, capturar: bool = True) -> Tuple[bool, str]:
    if capturar:
        resultado = subprocess.run(
            argumentos,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=entorno,
        )
        salida = (resultado.stdout or "") + (resultado.stderr or "")
        lineas = [linea for linea in salida.splitlines() if linea.strip()]
        resumen = "\n".join(lineas[-20:])
        return resultado.returncode == 0, resumen

    # Sin tuberías: algunos runners (testhost) no pueden abrir named pipes en
    # entornos confinados. La salida va directa a la consola del gestor.
    resultado = subprocess.run(argumentos, env=entorno)
    return resultado.returncode == 0, ""


def compilar(objetivo: str = "servidor", *, limpiar: bool = False,
             configuracion: str = "Debug") -> Tuple[bool, str]:
    """Compila un proyecto con los artefactos dentro de ``.dev/build``."""
    try:
        proyecto = _proyecto(objetivo)
    except (ValueError, FileNotFoundError) as error:
        return False, str(error)

    asegurar_build()
    if limpiar and BUILD_ARTIFACTS_DIR.exists():
        shutil.rmtree(BUILD_ARTIFACTS_DIR, ignore_errors=True)
        BUILD_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    entorno = entorno_servidor()
    argumentos = [
        _dotnet(), "build", str(proyecto),
        "-c", configuracion,
        "--nologo",
        "--artifacts-path", str(BUILD_ARTIFACTS_DIR),
    ]
    ok, resumen = _ejecutar(argumentos, entorno)
    estado = "OK" if ok else "ERROR"
    return ok, f"[{estado}] dotnet build {proyecto.name} ({configuracion})\n{resumen}"


def probar(objetivo: str = "servidor", *, filtro: str | None = None) -> Tuple[bool, str]:
    """Ejecuta xUnit del proyecto de pruebas con artefactos en ``.dev/build``."""
    try:
        _proyecto(objetivo)
    except (ValueError, FileNotFoundError) as error:
        return False, str(error)

    if not SERVIDOR_TESTS_CSPROJ.is_file():
        return False, f"No existe el proyecto de pruebas: {SERVIDOR_TESTS_CSPROJ}"

    asegurar_build()
    entorno = entorno_servidor()
    # `--artifacts-path` rompe testhost en esta versión de Test.Sdk; las
    # pruebas usan su bin/obj habitual (ya ignorado por git) y dejan resultados
    # y artefactos VSTest dentro de .dev/build.
    argumentos = [
        _dotnet(), "test", str(SERVIDOR_TESTS_CSPROJ),
        "-c", "Debug",
        "--nologo",
        "--results-directory", str(BUILD_RUNTIME_DIR / "test-results"),
    ]
    if filtro:
        argumentos += ["--filter", filtro]

    ok, _ = _ejecutar(argumentos, entorno, capturar=False)
    estado = "OK" if ok else "ERROR"
    return ok, f"[{estado}] dotnet test {SERVIDOR_TESTS_CSPROJ.name} (salida en consola)"


def estado_compilacion() -> Dict[str, object]:
    """Resumen de rutas y artefactos para diagnóstico."""
    asegurar_build()
    artefactos = [
        str(ruta)
        for ruta in BUILD_ARTIFACTS_DIR.rglob("*")
        if ruta.is_file() and ruta.suffix.lower() in {".dll", ".exe", ".pdb"}
    ]
    tamano = 0
    for ruta in BUILD_ARTIFACTS_DIR.rglob("*"):
        if ruta.is_file():
            tamano += ruta.stat().st_size

    return {
        "build": str(BUILD_DIR),
        "artefactos": str(BUILD_ARTIFACTS_DIR),
        "runtime": str(BUILD_RUNTIME_DIR),
        "existe": BUILD_DIR.is_dir(),
        "artefactos_net": len(artefactos),
        "bytes": tamano,
        "ejemplos": artefactos[:10],
        "proyectos": {clave: str(ruta) for clave, ruta in OBJETIVOS.items()},
    }
