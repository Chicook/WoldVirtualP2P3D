"""Módulo de Configuración de Entorno y Variables del Sistema (.dev)
Centraliza la preparación de variables de entorno, configuración de VS Code y Pytest.

La higiene del árbol (reubicar sueltos de la raíz, traer pytest.ini, limpiar
cachés y actualizar .github) vive en ``.dev/SubSistemaRTS/ReubicacionDRTSTM.py``;
aquí se mantienen fachadas con las mismas firmas para no romper llamadores.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from .rutas import (
    DEV_DIR,
    DEV_PYTEST_INI,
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
    VENV_DIR,
    VENV_PYTHON,
    VENV_PYTHONW,
    VSCODE_DIR,
)

_SUBSISTEMA_RTS = DEV_DIR / "SubSistemaRTS"


def _rts():
    """Carga perezosa del subsistema RTS (evita el ciclo de importación con este módulo)."""
    if str(_SUBSISTEMA_RTS) not in sys.path:
        sys.path.insert(0, str(_SUBSISTEMA_RTS))
    import ReubicacionDRTSTM  # noqa: E402  (depende del sys.path anterior)

    return ReubicacionDRTSTM


def obtener_python_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python prioritario (.python > venv).
    Si estricto=True, rechaza caer a sys.executable si no está contenido en .dev."""
    if PYTHON_EXE.is_file():
        return PYTHON_EXE
    if VENV_PYTHON.is_file():
        return VENV_PYTHON

    interp_actual = Path(sys.executable).resolve()
    dev_res = DEV_DIR.resolve()
    es_contenido = dev_res in interp_actual.parents

    if estricto and not es_contenido:
        raise RuntimeError(
            f"[VIOLACIÓN DE AISLAMIENTO ZERO TRUST] Fallback a sys.executable bloqueado: "
            f"'{interp_actual}' reside fuera del entorno aislado '{dev_res}'. "
            f"Instale las dependencias en .dev/.python o .dev/venv."
        )

    if not es_contenido:
        print(
            f"[AVISO SEGURIDAD ENTORNO] Fallback temporal a sys.executable ({interp_actual}) fuera de .dev. "
            f"Se recomienda utilizar el entorno aislado canónico en {DEV_DIR}.",
            file=sys.stderr
        )

    return interp_actual


def obtener_pythonw_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python sin ventana prioritario."""
    if PYTHONW_EXE.is_file():
        return PYTHONW_EXE
    if VENV_PYTHONW.is_file():
        return VENV_PYTHONW
    if PYTHON_EXE.is_file():
        return PYTHON_EXE
    return obtener_python_activo(estricto=estricto)


def configurar_variables_entorno() -> Dict[str, str]:
    """Configura las variables de entorno para que todo el sistema use las rutas canónicas de .dev."""
    DEV_DIR.mkdir(parents=True, exist_ok=True)
    PYTEST_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    RUFF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    PYCACHE_DIR.mkdir(parents=True, exist_ok=True)

    py_activo = obtener_python_activo()

    nuevos_valores = {
        "VIRTUAL_ENV": str(VENV_DIR),
        "PYTHONHOME": str(PYTHON_DIR),
        "WVP_PYTHON": str(py_activo),
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",  # Evita errores de registro/seguridad en Windows
        "PYTEST_CACHE_DIR": str(PYTEST_CACHE_DIR),
        "PYTEST_ADDOPTS": f"-o cache_dir={PYTEST_CACHE_DIR} -c {DEV_PYTEST_INI}",
        "RUFF_CACHE_DIR": str(RUFF_CACHE_DIR),
        # Todo bytecode compilado del ecosistema se escribe en .dev/pycache
        "PYTHONPYCACHEPREFIX": str(PYCACHE_DIR),
        "RFPRMN_RFC_DIR": str(RFC_DIR),
        "RFPRMN_PRY_DIR": str(PRY_DIR),
        "WVP_DEV_DIR": str(DEV_DIR),
        "WVP_SRC": str(TLLDCD_SRC),
    }

    for clave, valor in nuevos_valores.items():
        os.environ[clave] = valor

    # Añadir .python y Scripts del venv al PATH del proceso actual
    py_dir = str(PYTHON_DIR)
    scripts_dir = str(VENV_DIR / "Scripts")
    path_actual = os.environ.get("PATH", "")
    elementos_path = [py_dir, scripts_dir] + [
        p for p in path_actual.split(os.pathsep) if p not in (py_dir, scripts_dir)
    ]
    os.environ["PATH"] = os.pathsep.join(elementos_path)

    # Inyectar rutas en sys.path
    for p in (str(TLLDCD_SRC), str(STM_RFC_DIR), str(DEV_DIR)):
        if p not in sys.path:
            sys.path.insert(0, p)

    return nuevos_valores


def traer_pytest_ini() -> bool:
    """Trae pytest.ini desde la raíz del repositorio hacia .dev/pytest.ini."""
    return _rts().traer_pytest_ini()


def sincronizar_github_workflows(eliminar_de_raiz: bool = True, exportar_a_raiz: bool = False) -> Dict[str, Any]:
    """Consolida los workflows en .dev/SubSistemaRTS/.github/workflows.

    Por defecto absorbe lo que haya en la raíz y deja ``<raíz>/.github`` limpia;
    ``exportar_a_raiz=True`` despliega los canónicos para que GitHub Actions los
    ejecute (acción explícita y temporal).
    """
    return _rts().sincronizar_github_workflows(
        eliminar_de_raiz=eliminar_de_raiz,
        exportar_a_raiz=exportar_a_raiz,
    )


def buscar_archivos_dev_desperdigados() -> List[Dict[str, str]]:
    """Detecta archivos .yml, configuraciones o artefactos de desarrollo fuera de .dev."""
    return _rts().buscar_archivos_dev_desperdigados()


def verificar_github() -> Dict[str, Any]:
    """Compara los workflows canónicos de .dev con los desplegados en la raíz."""
    return _rts().verificar_github()


def actualizar_vscode_config() -> Path:
    """Actualiza .dev/.vscode/settings.json y launch.json con rutas portables dinámicas."""
    VSCODE_DIR.mkdir(parents=True, exist_ok=True)
    settings_file = VSCODE_DIR / "settings.json"
    launch_file = VSCODE_DIR / "launch.json"

    # Configuración portable utilizando ${workspaceFolder}
    config = {
        "python.defaultInterpreterPath": "${workspaceFolder}/.python/python.exe",
        "python.pythonPath": "${workspaceFolder}/.python/python.exe",
        "python-envs.defaultEnvManager": "ms-python.python:system",
        "python.analysis.extraPaths": [
            "${workspaceFolder}/../TLLDCD/src",
            "${workspaceFolder}/../STM_RFC/STM_RFPRMN",
            "${workspaceFolder}",
            "${workspaceFolder}/../../../../.."
        ],
        "python.autoComplete.extraPaths": [
            "${workspaceFolder}/../TLLDCD/src",
            "${workspaceFolder}/../STM_RFC/STM_RFPRMN",
            "${workspaceFolder}",
            "${workspaceFolder}/../../../../.."
        ],
        "python.testing.pytestEnabled": True,
        "python.testing.unittestEnabled": False,
        "python.testing.pytestArgs": [
            "-c", "${workspaceFolder}/pytest.ini",
            "-o", "cache_dir=${workspaceFolder}/.pytest_cache",
        ],
        "terminal.integrated.env.windows": {
            "PYTHONHOME": "${workspaceFolder}/.python",
            "WVP_PYTHON": "${workspaceFolder}/.python/python.exe",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
            "PYTEST_CACHE_DIR": "${workspaceFolder}/.pytest_cache",
            "RUFF_CACHE_DIR": "${workspaceFolder}/.ruff_cache",
            "PYTHONPYCACHEPREFIX": "${workspaceFolder}/pycache",
            "RFPRMN_RFC_DIR": "${workspaceFolder}/..",
            "RFPRMN_PRY_DIR": "${workspaceFolder}/../../../../SistemaPrincipal/PRY"
        }
    }

    settings_file.write_text(json.dumps(config, indent=4, ensure_ascii=False), encoding="utf-8")

    launch_config = {
        "version": "0.2.0",
        "configurations": [
            {
                "name": "RFPRMN (Fachada .dev)",
                "type": "debugpy",
                "request": "launch",
                "program": "${workspaceFolder}/../STM_RFC/STM_RFPRMN/RFPRMN.py",
                "python": "${workspaceFolder}/.python/python.exe",
                "args": ["--arranque"],
                "console": "integratedTerminal",
                "cwd": "${workspaceFolder}/../STM_RFC/STM_RFPRMN"
            },
            {
                "name": "Gestor Entorno (.dev)",
                "type": "debugpy",
                "request": "launch",
                "program": "${workspaceFolder}/gestor_entorno.py",
                "python": "${workspaceFolder}/.python/python.exe",
                "args": ["sincronizar"],
                "console": "integratedTerminal",
                "cwd": "${workspaceFolder}"
            },
            {
                "name": "Pytest (.dev)",
                "type": "debugpy",
                "request": "launch",
                "module": "pytest",
                "python": "${workspaceFolder}/.python/python.exe",
                "args": ["-c", "${workspaceFolder}/pytest.ini", "-o", "cache_dir=${workspaceFolder}/.pytest_cache"],
                "console": "integratedTerminal",
                "cwd": "${workspaceFolder}"
            }
        ]
    }
    launch_file.write_text(json.dumps(launch_config, indent=4, ensure_ascii=False), encoding="utf-8")

    return settings_file


def limpiar_cache_raiz() -> bool:
    """Si se generó algún .pytest_cache o .ruff_cache en la raíz, lo limpia con salvaguardas."""
    return _rts().limpiar_cache_raiz()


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
        for a in args:
            if not a.startswith("-"):
                p_dev = DEV_DIR / a
                p_root = REPO_ROOT / a
                if p_dev.exists():
                    args_completos.append(str(p_dev))
                elif p_root.exists():
                    args_completos.append(str(p_root))
                else:
                    args_completos.append(a)
            else:
                args_completos.append(a)
    else:
        args_completos.append(str(DEV_DIR / "tests"))

    resultado = subprocess.run(args_completos, cwd=str(REPO_ROOT))
    limpiar_cache_raiz()
    traer_pytest_ini()
    return resultado.returncode
