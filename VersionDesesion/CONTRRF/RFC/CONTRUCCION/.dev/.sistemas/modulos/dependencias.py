"""Módulo de Gestión y Verificación de Dependencias (.dev)
WoldVirtualP2P3D · Versión canónica modular

Verifica el estado de dependencias del entorno de desarrollo:
- .NET 8 SDK y paquetes NuGet requeridos
- Python local (.dev/.python y .dev/venv) y paquetes pip
- DLLs nativas de seguridad de Windows (DPAPI, NCrypt, BCrypt, TBS, Kernel32)
- Recursos de construcción y paquetes volátiles de Godot
"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .rutas import (
    DEV_DIR,
    DEV_GITHUB_DIR,
    DEV_GITHUB_WORKFLOWS_DIR,
    DEV_PYTEST_INI,
    ESCENA_CANONICA_VISOR,
    GODOT_PROJECT_FILE,
    PYTHON_EXE,
    REPO_ROOT,
    VENV_PYTHON,
    VISOR_CSPROJ,
    VISOR_HERRAMIENTAS_DIR,
    VSCODE_DIR,
    localizar_dotnet,
)

DEPENDENCIAS_JSON = DEV_DIR / "dependencias.json"

# El informe se guarda solo en tiempo de ejecucion en ctrmd y se borra al cerrar.
_CTRMD = DEV_DIR.parent / "CelebroLC" / "STMPY" / "ConsTructorBKPRCN" / "ctrmd"
_INFORME_CTRMD = "informe_dependencias.txt"


def _guardar_informe_en_ctrmd(texto: str) -> Path:
    """Crea ctrmd, guarda el informe y registra su borrado al cerrar."""
    import atexit

    _CTRMD.mkdir(parents=True, exist_ok=True)
    if not getattr(sys, "_dependencias_ctrmd_registrado", False):
        atexit.register(_cerrar_ctrmd)
        setattr(sys, "_dependencias_ctrmd_registrado", True)
    ruta = _CTRMD / _INFORME_CTRMD
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def _cerrar_ctrmd() -> None:
    """Borra el informe creado por este modulo al cerrar la sesion."""
    if _CTRMD.is_dir():
        try:
            (_CTRMD / _INFORME_CTRMD).unlink(missing_ok=True)
        except OSError:
            pass


# Importa el verificador del modulo STM BLK6STM2 (clase VerificadorRequisitos).
# Se carga por ruta de archivo para que el editor resuelva el import.
import importlib.util as _importlib_util

_STMPY_DIR = DEV_DIR.parent / "CelebroLC" / "STMPY"


def _cargar_blk6() -> Any:
    """Carga stm2/BLK6STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / "BLK6STM2.py"
    clave = "_stm_blk6stm2"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_blk6 = _cargar_blk6()
_verificador = _blk6.VerificadorRequisitos(python_exe=PYTHON_EXE, repo_root=REPO_ROOT)


def verificar_dlls_nativas() -> List[Dict[str, Any]]:
    """Comprueba las DLL nativas con VerificadorRequisitos.verificar_dlls."""
    return _verificador.verificar_dlls()


def verificar_dotnet_sdk() -> Dict[str, Any]:
    """Comprueba el SDK de .NET con VerificadorRequisitos.verificar_dotnet."""
    return _verificador.verificar_dotnet()


def obtener_version_python_dev() -> Dict[str, Any]:
    """Inspecciona el Python canonico con VerificadorRequisitos."""
    return _verificador.obtener_version_python()


def verificar_paquetes_python() -> Dict[str, Any]:
    """Comprueba módulos requeridos en el entorno Python activo."""
    modulos = ["websockets", "requests", "json", "hashlib", "ctypes"]
    estado_modulos = {}

    for mod in modulos:
        try:
            __import__(mod)
            estado_modulos[mod] = True
        except ImportError:
            estado_modulos[mod] = False

    return {
        "interprete_actual": sys.executable,
        "es_local_dev": str(DEV_DIR) in sys.executable,
        "python_dev": obtener_version_python_dev(),
        "modulos": estado_modulos,
    }


def verificar_recursos_visor() -> Dict[str, Any]:
    """Comprueba recursos requeridos para compilar y empaquetar el Visor 3D."""
    csproj_ok = VISOR_CSPROJ.is_file()
    godot_ok = GODOT_PROJECT_FILE.is_file()
    escena_ok = ESCENA_CANONICA_VISOR.is_file()

    copia_dir = VISOR_HERRAMIENTAS_DIR / "CopiaDeSeguridad"
    zip_godot = (copia_dir / "constructor_godot.zip").is_file()
    zip_mundo = (copia_dir / "actualizacion_v2.8.4.zip").is_file()

    return {
        "csproj_existe": csproj_ok,
        "godot_proy_existe": godot_ok,
        "escena_fijada_existe": escena_ok,
        "zip_godot_existe": zip_godot,
        "zip_mundo_existe": zip_mundo,
    }


# Importa el gestor del modulo STM BLK7STM2 (clase GestorDependenciasDev).
def _cargar_blk7() -> Any:
    """Carga stm2/BLK7STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / "BLK7STM2.py"
    clave = "_stm_blk7stm2"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_gestion = _cargar_blk7().GestorDependenciasDev(python_exe=PYTHON_EXE, repo_root=REPO_ROOT)


def verificar_centralizacion_dev() -> Dict[str, Any]:
    """Centralizacion de .dev con GestorDependenciasDev.verificar_centralizacion_dev."""
    return _gestion.verificar_centralizacion_dev()


def comprobar_todas_dependencias() -> Dict[str, Any]:
    """Informe integral de dependencias con GestorDependenciasDev."""
    return _gestion.comprobar_todas_dependencias()


def formatear_informe_dependencias() -> str:
    """Informe en texto con GestorDependenciasDev; lo guarda en ctrmd al ejecutar."""
    texto = _gestion.formatear_informe_dependencias()
    _guardar_informe_en_ctrmd(texto)
    return texto