"""Módulo de Configuración de Entorno y Variables del Sistema (.dev)
Centraliza la preparación de variables de entorno, configuración de VS Code y Pytest.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

from .rutas import (
    DEV_DIR,
    DEV_PYTEST_INI,
    GITHUB_DIR,
    PRY_DIR,
    PYCACHE_DIR,
    PYTEST_CACHE_DIR,
    PYTHON_DIR,
    PYTHON_EXE,
    PYTHONW_EXE,
    REPO_ROOT,
    RFC_DIR,
    RUFF_CACHE_DIR,
    STM_RFC_DIR,
    TLLDCD_SRC,
    TRAE_DIR,
    TRAE_RAIZ,
    VENV_DIR,
    VENV_PYTHON,
    VENV_PYTHONW,
    VSCODE_DIR,
    asegurar_ruta_en_repositorio,
)


# Importa el gestor del modulo STM BLK8STM2 (clase EntornoPythonDev).
import importlib.util as _importlib_util

_STMPY_DIR = DEV_DIR.parent / "CelebroLC" / "STMPY"


def _cargar_blk8():
    """Carga stm2/BLK8STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / "BLK8STM2.py"
    clave = "_stm_blk8stm2"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_entorno = _cargar_blk8().EntornoPythonDev(dev_dir=DEV_DIR, repo_root=REPO_ROOT)


def obtener_python_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python prioritario (.python > venv)."""
    return _entorno.obtener_python_activo(estricto=estricto)


def obtener_pythonw_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python sin ventana prioritario."""
    return _entorno.obtener_pythonw_activo(estricto=estricto)


def configurar_variables_entorno() -> Dict[str, str]:
    """Configura las variables de entorno del proceso hacia las rutas de .dev."""
    return _entorno.configurar_variables_entorno()


def traer_pytest_ini() -> bool:
    """Trae pytest.ini de la raíz del repositorio hacia .dev/pytest.ini."""
    return _entorno.traer_pytest_ini()


def buscar_archivos_dev_desperdigados() -> List[Dict[str, str]]:
    """Detecta .yml, configuraciones o artefactos de desarrollo fuera de .dev."""
    desperdigados: List[Dict[str, str]] = []
    patrones = ["*.yml", "*.yaml", "pytest.ini", "tox.ini", ".ruff.toml"]
    base = REPO_ROOT / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION"
    for directorio in (base / "TLLDCD" / "src", base / "STM_RFC"):
        if not directorio.is_dir():
            continue
        for patron in patrones:
            for archivo in directorio.rglob(patron):
                desperdigados.append({
                    "archivo": str(archivo.relative_to(REPO_ROOT)),
                    "tipo": patron,
                    "sugerencia": "Reubicar en .dev o gestionar desde gestor_entorno.py",
                })
    return desperdigados


# Importa el centralizador del modulo STM BLK9STM2 (clase CentralizadorConfigDev).
def _cargar_blk9():
    """Carga stm2/BLK9STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / "BLK9STM2.py"
    clave = "_stm_blk9stm2"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_centralizador = _cargar_blk9().CentralizadorConfigDev(dev_dir=DEV_DIR, repo_root=REPO_ROOT)


def traer_github_config() -> bool:
    """Trae .github (workflows) desde la raíz del repositorio hacia .dev/.github."""
    return _centralizador.traer_github_config()


def traer_trae_config() -> bool:
    """Trae .trae (reglas del asistente) desde la raíz hacia .dev/.trae."""
    return _centralizador.traer_trae_config()


# Importa el actualizador del modulo STM BLK10STM2 (clase ActualizadorVSCode).
def _cargar_blk10():
    """Carga stm2/BLK10STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _STMPY_DIR / "stm2" / "BLK10STM2.py"
    clave = "_stm_blk10stm2"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {ruta}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_vscode = _cargar_blk10().ActualizadorVSCode(vscode_dir=VSCODE_DIR)


def actualizar_vscode_config() -> Path:
    """Actualiza .dev/.vscode/settings.json y launch.json portables."""
    return _vscode.actualizar_vscode_config()


def limpiar_cache_raiz() -> bool:
    """Si se generó algún .pytest_cache o .ruff_cache en la raíz, lo limpia con salvaguardas Zero Trust."""
    borrado = False
    directorios_permitidos = {".pytest_cache", ".ruff_cache"}

    for nombre in directorios_permitidos:
        cache_raiz = (REPO_ROOT / nombre).resolve()

        # Salvaguardas críticas:
        # 1. El nombre debe ser estrictamente uno de los directorios de caché permitidos
        if cache_raiz.name not in directorios_permitidos:
            continue
        # 2. Debe ser hijo directo de REPO_ROOT (nunca REPO_ROOT ni directorios superiores)
        if cache_raiz.parent != REPO_ROOT.resolve():
            continue
        # 3. Validar contención en repositorio
        if not asegurar_ruta_en_repositorio(cache_raiz):
            continue

        if cache_raiz.is_symlink():
            try:
                cache_raiz.unlink()
                borrado = True
            except Exception as err:
                print(f"[AVISO SEGURIDAD] Error al desvincular symlink de caché {cache_raiz}: {err}")
        elif cache_raiz.is_dir():
            try:
                shutil.rmtree(cache_raiz)
                borrado = True
            except Exception as err:
                print(f"[AVISO SEGURIDAD] Error al limpiar caché {cache_raiz}: {err}")

    return borrado

def ejecutar_pytest(args: Optional[List[str]] = None) -> int:
    """Ejecuta pytest forzando que se use .dev/pytest.ini y cache_dir=.dev/.pytest_cache."""
    configurar_variables_entorno()
    traer_pytest_ini()
    limpiar_cache_raiz()

    py = obtener_python_activo()
    args_completos = [
        str(py),
        "-m",
        "pytest",
        "-c",
        str(DEV_PYTEST_INI),
        "-o",
        f"cache_dir={PYTEST_CACHE_DIR}",
    ]
    if args:
        args_completos.extend(args)
    else:
        args_completos.append(str(DEV_DIR / "tests"))

    resultado = subprocess.run(args_completos, cwd=str(REPO_ROOT))
    limpiar_cache_raiz()
    traer_pytest_ini()
    return resultado.returncode
