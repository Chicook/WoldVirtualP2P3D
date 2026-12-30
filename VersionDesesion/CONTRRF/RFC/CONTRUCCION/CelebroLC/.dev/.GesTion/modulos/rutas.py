"""Resolución modular y centralizada de las rutas del entorno ``.dev``.

``GestorRutas`` conoce la jerarquía del repositorio y cada ruta de runtime,
fuentes, herramientas y artefactos. ``RUTAS`` es la instancia canónica. Los
aliases de módulo preservan compatibilidad con los módulos existentes mientras
estos migran gradualmente a consumir la instancia.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


class GestorRutas:
    """Calcula las rutas del proyecto a partir de la raíz `.dev`."""

    def __init__(self, dev_dir: Path | str | None = None, plataforma: str | None = None) -> None:
        modulo_actual = Path(__file__).resolve().parent
        if dev_dir is not None:
            self.DEV_DIR = Path(dev_dir).resolve()
        else:
            carpeta = modulo_actual.parent
            if carpeta.name != ".dev" and carpeta.parent.name == ".dev":
                carpeta = carpeta.parent
            self.DEV_DIR = carpeta.resolve()
        self.MODULOS_DIR = self.DEV_DIR / "modulos"
        self.CONTRUCCION_DIR = self.DEV_DIR.parent
        # Layout nuevo: E:/CelebroLC (contiene STMPY, python y lucIA).
        self._layout_nuevo = (
            (self.CONTRUCCION_DIR / "STMPY").is_dir()
            and (self.CONTRUCCION_DIR / "python").is_dir()
        )
        if self._layout_nuevo:
            self.RFC_DIR = self.CONTRUCCION_DIR
            self.CONTRRF_DIR = self.CONTRUCCION_DIR
            self.VERSION_DIR = self.CONTRUCCION_DIR
            self.REPO_ROOT = self.CONTRUCCION_DIR
        else:
            self.RFC_DIR = self.CONTRUCCION_DIR.parent
            self.CONTRRF_DIR = self.RFC_DIR.parent
            self.VERSION_DIR = self.CONTRRF_DIR.parent
            self.REPO_ROOT = self.VERSION_DIR.parent

        # Runtime y herramientas exclusivos de .dev.
        # D3 (ADR D1-D7): el layout del intérprete depende del SO anfitrión:
        # Windows usa Scripts/python.exe; POSIX (Linux CI) usa bin/python.
        # `plataforma` permite inyectar el SO en tests sin parchear os.name
        # (pathlib decide WindowsPath/PosixPath con os.name en tiempo real).
        es_windows = (plataforma if plataforma is not None else os.name) == "nt"
        self.PYTHON_DIR = (self.CONTRUCCION_DIR / "python" / "3.15"
                           if self._layout_nuevo else self.DEV_DIR / ".python")
        self.PYTHON_EXE = self.PYTHON_DIR / ("python.exe" if es_windows else "bin/python")
        self.PYTHONW_EXE = self.PYTHON_DIR / ("pythonw.exe" if es_windows else "bin/python")
        self.GESTOR_ENTORNO_PY = self.DEV_DIR / "gestor_entorno.py"
        self.REQUIREMENTS_TXT = self.DEV_DIR / "requirements.txt"
        self.DEPENDENCIAS_JSON = self.DEV_DIR / "dependencias.json"
        self.VENV_DIR = (self.CONTRUCCION_DIR / "lucIA"
                         if self._layout_nuevo else self.DEV_DIR / "venv")
        self.VENV_PYTHON = self.VENV_DIR / ("Scripts/python.exe" if es_windows else "bin/python")
        self.VENV_PYTHONW = self.VENV_DIR / ("Scripts/pythonw.exe" if es_windows else "bin/python")
        self.PYTEST_CACHE_DIR = self.DEV_DIR / ".pytest_cache"
        self.RUFF_CACHE_DIR = self.DEV_DIR / ".ruff_cache"
        self.PYCACHE_DIR = self.DEV_DIR / "pycache"
        self.PIP_CACHE_DIR = self.DEV_DIR / "pip-cache"
        self.IPFS_DIR = self.DEV_DIR / ".ipfs"
        self.VSCODE_DIR = self.DEV_DIR / ".vscode"
        self.DEV_PYTEST_INI = self.DEV_DIR / "pytest.ini"
        self.DEV_GITHUB_DIR = self.DEV_DIR / ".github"
        self.DEV_GITHUB_WORKFLOWS_DIR = self.DEV_GITHUB_DIR / "workflows"
        self.REPO_GITHUB_DIR = self.REPO_ROOT / ".github"
        self.REPO_GITHUB_WORKFLOWS_DIR = self.REPO_GITHUB_DIR / "workflows"
        self.TRAE_DIR = self.DEV_DIR / ".trae"
        self.TRAE_RAIZ = self.REPO_ROOT / ".trae"

        # Taller, proyectos y fuentes heredadas.
        self.TLLDCD_DIR = (self.CONTRUCCION_DIR / "STMPY" / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD"
                           if self._layout_nuevo else self.CONTRUCCION_DIR / "TLLDCD")
        self.TLLDCD_SRC = self.TLLDCD_DIR / "src"
        self.STM_RFC_DIR = (
            self.CONTRUCCION_DIR / "STMPY" / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC"
            if self._layout_nuevo else self.CONTRUCCION_DIR / "STM_RFC" / "STM_RFPRMN"
        )
        self.REFACTOR_DIR = self.CONTRUCCION_DIR / "Refactorizacion"
        self.LC_TRABAJANDO_DIR = (
            self.CONTRUCCION_DIR / "STMPY" / "ConstruccionDeVersionLC" / "PRY" / "LCtrabajando"
            if self._layout_nuevo else self.CONTRUCCION_DIR / "LCtrabajando"
        )
        self.PRY_DIR = self.VERSION_DIR / "SistemaPrincipal" / "PRY"
        self.PRY_ARCHIVOS_DIR = self.PRY_DIR / "Archivo" / "VersionesDeRefuerzo"

        # Servicios Python.
        self.BLOCKCHAIN_DIR = self.TLLDCD_SRC / "STM_BKCH" / "stm_bkch1"
        self.BLOCKCHAIN_SCRIPT = self.BLOCKCHAIN_DIR / "servidor_oficial.py"
        self.LEDGER_PATH = self.TLLDCD_SRC / "STM_CH" / "blockchain_ledger.json"
        self.PSNRL_DIR = self.TLLDCD_SRC / "STM_CH" / "PSNRL"
        self.LUCIA_DIR = (
            self.TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D" / "lucia3D"
            / "GLTF_lucIA" / "celebro_3D" / "puente_3D"
        )
        self.LUCIA_SCRIPT = self.LUCIA_DIR / "servidor_lucia.py"

        # Visor Windows, seguridad y lanzadores.
        self.VISOR_BASE_DIR = self.TLLDCD_SRC / "VSC#" / "Visor3Ddesarrollo"
        self.VISOR_HERRAMIENTAS_DIR = self.VISOR_BASE_DIR / "HerraMientas"
        self.VISOR_CSPROJ = self.VISOR_HERRAMIENTAS_DIR / "Visor3D.csproj"
        self.VISOR_OUTPUT_DIR = (
            self.VISOR_HERRAMIENTAS_DIR / "bin" / "Debug" / "net8.0-windows" / "win-x64"
        )
        self.VISOR_OUTPUT_DLL = self.VISOR_OUTPUT_DIR / "DAOLCDMWoldVirtualP2P3Dv*.dll"
        self.VISOR_OUTPUT_EXE = self.VISOR_OUTPUT_DIR / "DAOLCDMWoldVirtualP2P3Dv*.exe"
        self.SEGURIDAD_DIR = self.VISOR_BASE_DIR / "Seguridad"
        self.SEGURIDAD_SESION_UNICA_DIR = self.SEGURIDAD_DIR / "SeguridadSesionUnica"
        self.SMTPLC_DIR = self.VISOR_BASE_DIR / "Seguridad" / "SMTPLC"
        self.ARRANQUE_CUENTA_CS = self.SEGURIDAD_SESION_UNICA_DIR / "ArranqueCuenta.cs"
        self.MAQUINA_HUELLA_CS = self.SEGURIDAD_SESION_UNICA_DIR / "MaquinaHuellaDigital.cs"
        self.REGISTRO_PC_UNICO_CS = self.SEGURIDAD_SESION_UNICA_DIR / "RegistroPcUnico.cs"
        self.REINICIO_CUENTA_CS = self.SEGURIDAD_SESION_UNICA_DIR / "ReinicioCuenta.cs"
        self.SESION_UNICA_GUARDA_CS = self.SEGURIDAD_SESION_UNICA_DIR / "SesionUnicaGuarda.cs"
        self.LUCIA_BAT_VISOR = self.VISOR_HERRAMIENTAS_DIR / "Iniciar_Lucia_Visor.bat"
        self.LUCIA_PS1_VISOR = self.VISOR_HERRAMIENTAS_DIR / "Iniciar_Lucia_Visor.ps1"
        self.LANZAR_BAT = self.VISOR_HERRAMIENTAS_DIR / "Lanzar.bat"

        # Mundo Godot.
        self.GODOT_PROY_DIR = self.TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D"
        self.GODOT_PROJECT_FILE = self.GODOT_PROY_DIR / "project.godot"
        self.ESCENA_CANONICA_VISOR = self.GODOT_PROY_DIR / "WoldVirtual3DP2P.tscn"
        self.ESCENA_CANONICA_RES = "res://WoldVirtual3DP2P.tscn"
        self.ESCENA_CANONICA_UID = "uid://5bh8su08n101"

    def desde_dev(self, *partes: str) -> Path:
        """Resuelve una ruta relativa a `.dev`."""
        return self.DEV_DIR.joinpath(*partes)

    def desde_repo(self, *partes: str) -> Path:
        """Resuelve una ruta relativa a la raíz del checkout."""
        return self.REPO_ROOT.joinpath(*partes)

    def asegurar_en_repositorio(self, ruta: Path | str) -> bool:
        """Comprueba que una ruta resuelta quede dentro del checkout."""
        try:
            candidata = Path(ruta).resolve()
            return candidata == self.REPO_ROOT or self.REPO_ROOT in candidata.parents
        except (OSError, RuntimeError, ValueError):
            return False

    def validar_frontera_carpetas(self) -> tuple[bool, list[str]]:
        """Comprueba que las rutas canónicas no escapen de la raíz del repo."""
        rutas = (
            ("VERSION_DIR", self.VERSION_DIR), ("CONTRRF_DIR", self.CONTRRF_DIR),
            ("RFC_DIR", self.RFC_DIR), ("CONTRUCCION_DIR", self.CONTRUCCION_DIR),
            ("DEV_DIR", self.DEV_DIR), ("PYTHON_DIR", self.PYTHON_DIR),
            ("VENV_DIR", self.VENV_DIR), ("TLLDCD_DIR", self.TLLDCD_DIR),
            ("TLLDCD_SRC", self.TLLDCD_SRC), ("BLOCKCHAIN_DIR", self.BLOCKCHAIN_DIR),
            ("LUCIA_DIR", self.LUCIA_DIR), ("VISOR_BASE_DIR", self.VISOR_BASE_DIR),
            ("VISOR_HERRAMIENTAS_DIR", self.VISOR_HERRAMIENTAS_DIR),
            ("SEGURIDAD_DIR", self.SEGURIDAD_DIR),
            ("SEGURIDAD_SESION_UNICA_DIR", self.SEGURIDAD_SESION_UNICA_DIR),
            ("GODOT_PROY_DIR", self.GODOT_PROY_DIR),
        )
        errores = [
            f"VIOLACIÓN DE FRONTERA: {nombre} ({ruta}) se resuelve fuera de {self.REPO_ROOT}"
            for nombre, ruta in rutas if not self.asegurar_en_repositorio(ruta)
        ]
        return not errores, errores

    def localizar_dotnet(self) -> Path | None:
        """Localiza dotnet en PATH o en ubicaciones habituales del sistema."""
        en_path = shutil.which("dotnet")
        if en_path:
            return Path(en_path)
        candidatos: list[Path] = []
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(variable)
            if base:
                candidatos.append(Path(base) / "dotnet" / "dotnet.exe")
        local = os.environ.get("LOCALAPPDATA")
        if local:
            candidatos.append(Path(local) / "Microsoft" / "dotnet" / "dotnet.exe")
        candidatos.extend(Path(f"{unidad}:/Program Files/dotnet/dotnet.exe") for unidad in "CDEFGH")
        return next((ruta for ruta in candidatos if ruta.is_file()), None)


RUTAS = GestorRutas()

# Aliases de compatibilidad: todas sus rutas proceden de la instancia canónica.
MODULOS_DIR = RUTAS.MODULOS_DIR
DEV_DIR = RUTAS.DEV_DIR
CONTRUCCION_DIR = RUTAS.CONTRUCCION_DIR
RFC_DIR = RUTAS.RFC_DIR
CONTRRF_DIR = RUTAS.CONTRRF_DIR
VERSION_DIR = RUTAS.VERSION_DIR
REPO_ROOT = RUTAS.REPO_ROOT
PYTHON_DIR = RUTAS.PYTHON_DIR
PYTHON_EXE = RUTAS.PYTHON_EXE
PYTHONW_EXE = RUTAS.PYTHONW_EXE
GESTOR_ENTORNO_PY = RUTAS.GESTOR_ENTORNO_PY
REQUIREMENTS_TXT = RUTAS.REQUIREMENTS_TXT
DEPENDENCIAS_JSON = RUTAS.DEPENDENCIAS_JSON
VENV_DIR = RUTAS.VENV_DIR
VENV_PYTHON = RUTAS.VENV_PYTHON
VENV_PYTHONW = RUTAS.VENV_PYTHONW
PYTEST_CACHE_DIR = RUTAS.PYTEST_CACHE_DIR
RUFF_CACHE_DIR = RUTAS.RUFF_CACHE_DIR
PYCACHE_DIR = RUTAS.PYCACHE_DIR
PIP_CACHE_DIR = RUTAS.PIP_CACHE_DIR
IPFS_DIR = RUTAS.IPFS_DIR
VSCODE_DIR = RUTAS.VSCODE_DIR
DEV_PYTEST_INI = RUTAS.DEV_PYTEST_INI
DEV_GITHUB_DIR = RUTAS.DEV_GITHUB_DIR
DEV_GITHUB_WORKFLOWS_DIR = RUTAS.DEV_GITHUB_WORKFLOWS_DIR
REPO_GITHUB_DIR = RUTAS.REPO_GITHUB_DIR
REPO_GITHUB_WORKFLOWS_DIR = RUTAS.REPO_GITHUB_WORKFLOWS_DIR
TRAE_DIR = RUTAS.TRAE_DIR
TRAE_RAIZ = RUTAS.TRAE_RAIZ
TLLDCD_DIR = RUTAS.TLLDCD_DIR
TLLDCD_SRC = RUTAS.TLLDCD_SRC
STM_RFC_DIR = RUTAS.STM_RFC_DIR
REFACTOR_DIR = RUTAS.REFACTOR_DIR
LC_TRABAJANDO_DIR = RUTAS.LC_TRABAJANDO_DIR
PRY_DIR = RUTAS.PRY_DIR
PRY_ARCHIVOS_DIR = RUTAS.PRY_ARCHIVOS_DIR
BLOCKCHAIN_DIR = RUTAS.BLOCKCHAIN_DIR
BLOCKCHAIN_SCRIPT = RUTAS.BLOCKCHAIN_SCRIPT
LEDGER_PATH = RUTAS.LEDGER_PATH
PSNRL_DIR = RUTAS.PSNRL_DIR
LUCIA_DIR = RUTAS.LUCIA_DIR
LUCIA_SCRIPT = RUTAS.LUCIA_SCRIPT
VISOR_BASE_DIR = RUTAS.VISOR_BASE_DIR
VISOR_HERRAMIENTAS_DIR = RUTAS.VISOR_HERRAMIENTAS_DIR
VISOR_CSPROJ = RUTAS.VISOR_CSPROJ
VISOR_OUTPUT_DIR = RUTAS.VISOR_OUTPUT_DIR
VISOR_OUTPUT_DLL = RUTAS.VISOR_OUTPUT_DLL
VISOR_OUTPUT_EXE = RUTAS.VISOR_OUTPUT_EXE
SEGURIDAD_DIR = RUTAS.SEGURIDAD_DIR
SEGURIDAD_SESION_UNICA_DIR = RUTAS.SEGURIDAD_SESION_UNICA_DIR
SMTPLC_DIR = RUTAS.SMTPLC_DIR
ARRANQUE_CUENTA_CS = RUTAS.ARRANQUE_CUENTA_CS
MAQUINA_HUELLA_CS = RUTAS.MAQUINA_HUELLA_CS
REGISTRO_PC_UNICO_CS = RUTAS.REGISTRO_PC_UNICO_CS
REINICIO_CUENTA_CS = RUTAS.REINICIO_CUENTA_CS
SESION_UNICA_GUARDA_CS = RUTAS.SESION_UNICA_GUARDA_CS
LUCIA_BAT_VISOR = RUTAS.LUCIA_BAT_VISOR
LUCIA_PS1_VISOR = RUTAS.LUCIA_PS1_VISOR
LANZAR_BAT = RUTAS.LANZAR_BAT
GODOT_PROY_DIR = RUTAS.GODOT_PROY_DIR
GODOT_PROJECT_FILE = RUTAS.GODOT_PROJECT_FILE
ESCENA_CANONICA_VISOR = RUTAS.ESCENA_CANONICA_VISOR
ESCENA_CANONICA_RES = RUTAS.ESCENA_CANONICA_RES
ESCENA_CANONICA_UID = RUTAS.ESCENA_CANONICA_UID


def localizar_dotnet() -> Path | None:
    return RUTAS.localizar_dotnet()


def asegurar_ruta_en_repositorio(ruta: Path | str) -> bool:
    return RUTAS.asegurar_en_repositorio(ruta)


def validar_frontera_carpetas() -> tuple[bool, list[str]]:
    return RUTAS.validar_frontera_carpetas()
