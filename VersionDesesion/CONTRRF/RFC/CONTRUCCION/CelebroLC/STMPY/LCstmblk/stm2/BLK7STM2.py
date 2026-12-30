"""
BLK7STM2 - Informe de dependencias y centralizacion de .dev del sistema STM.

Que hace:
  - Comprueba que los artefactos de desarrollo (.github, pytest.ini, .vscode)
    esten centralizados en la carpeta .dev.
  - Comprueba los modulos Python instalados y los recursos del Visor 3D.
  - Reune el estado de .NET, DLL nativas, Python, centralizacion y recursos
    con el verificador BLK6STM2 y genera un informe de texto para consola.

Estructura:
  - `GestorDependenciasDev`: clase principal con funciones claras por area
    (verificar_centralizacion_dev, verificar_paquetes_python,
    verificar_recursos_visor, comprobar_todas_dependencias,
    formatear_informe_dependencias).
  - `GestorDependenciasDev.CacheResultados`: clase anidada con la subrutina
    `obtener()`, que guarda cada comprobacion para no repetirla en llamadas
    seguidas (evita globs y subprocesos repetidos).

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import importlib.util as _importlib_util  # carga BLK6STM2 por ruta de archivo
import sys  # registro de modulos y interprete activo
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name in ("stm1", "stm2") else _BASE
def _layout() -> tuple[Path, Path, Path, Path, Path]:
    """Devuelve (raiz, sistema, tlldcd_src, python_exe, venv_python)."""
    padre = _RAIZ.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        tlldcd = _RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"
        return (padre, padre, tlldcd, padre / "python" / "3.15" / "python.exe",
                padre / "lucIA" / "Scripts" / "python.exe")
    sistema = padre.parent
    dev = sistema / ".dev"
    return (sistema.parents[3], sistema, sistema / "TLLDCD" / "src",
            dev / ".python" / "python.exe", dev / "venv" / "Scripts" / "python.exe")


REPO_ROOT, _CONTRUCCION, _TLLDCD_SRC, PYTHON_EXE, VENV_PYTHON = _layout()

DEV_DIR: Path = _CONTRUCCION / ".dev"
DEV_GITHUB_DIR: Path = DEV_DIR / ".github"
DEV_GITHUB_WORKFLOWS_DIR: Path = DEV_GITHUB_DIR / "workflows"
DEV_PYTEST_INI: Path = DEV_DIR / "pytest.ini"
VSCODE_DIR: Path = DEV_DIR / ".vscode"

VISOR_HERRAMIENTAS_DIR: Path = (
    _TLLDCD_SRC / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas"
)
VISOR_CSPROJ: Path = VISOR_HERRAMIENTAS_DIR / "Visor3D.csproj"
GODOT_PROY_DIR: Path = _TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D"
GODOT_PROJECT_FILE: Path = GODOT_PROY_DIR / "project.godot"
ESCENA_CANONICA_VISOR: Path = GODOT_PROY_DIR / "WoldVirtual3DP2P.tscn"


def _cargar_blk6() -> Any:
    """Carga stm2/BLK6STM2.py por ruta de archivo y lo registra en sys.modules."""
    ruta = _BASE / "BLK6STM2.py"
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


__all__ = [
    "DEV_DIR",
    "PYTHON_EXE",
    "GestorDependenciasDev",
    "verificar_centralizacion_dev",
    "verificar_paquetes_python",
    "verificar_recursos_visor",
    "comprobar_todas_dependencias",
    "formatear_informe_dependencias",
]


# ================================================================== clase principal
class GestorDependenciasDev:
    """Comprueba centralizacion, recursos y dependencias del ecosistema .dev.

    Funciones especificas:
      - `verificar_centralizacion_dev()`: artefactos dentro de .dev.
      - `verificar_paquetes_python()`: modulos Python requeridos.
      - `verificar_recursos_visor()`: archivos para compilar el Visor 3D.
      - `comprobar_todas_dependencias()`: informe completo en diccionario.
      - `formatear_informe_dependencias()`: informe completo en texto.

    Clase anidada:
      - `CacheResultados`: subrutina `obtener()` que guarda cada resultado
        para no repetir comprobaciones en llamadas seguidas.
    """

    MODULOS_PYTHON: tuple[str, ...] = ("websockets", "requests", "json", "hashlib", "ctypes")

    class CacheResultados:
        """Guarda resultados de comprobaciones para no repetirlas."""

        def __init__(self) -> None:
            self._datos: dict[str, Any] = {}
            self.aciertos: int = 0
            self.fallos: int = 0

        def obtener(self, clave: str, funcion: Any) -> Any:
            """Devuelve el valor guardado o ejecuta `funcion()` y lo guarda."""
            if clave in self._datos:
                self.aciertos += 1
                return self._datos[clave]
            self.fallos += 1
            valor = funcion()
            self._datos[clave] = valor
            return valor

        def limpiar(self) -> None:
            """Vacia la cache para permitir comprobar de nuevo."""
            self._datos.clear()

    def __init__(
        self,
        python_exe: Path | None = None,
        repo_root: Path | None = None,
        usar_cache: bool = True,
    ) -> None:
        self.python_exe = Path(python_exe) if python_exe is not None else PYTHON_EXE
        self.repo_root = Path(repo_root) if repo_root is not None else REPO_ROOT
        self.usar_cache = usar_cache
        self.cache = self.CacheResultados()
        self._blk6 = _cargar_blk6()
        self._verificador = self._blk6.VerificadorRequisitos(
            python_exe=self.python_exe,
            repo_root=self.repo_root,
        )

    def _con_cache(self, clave: str, funcion: Any) -> Any:
        """Usa la cache si esta activa; si no, ejecuta la funcion."""
        if self.usar_cache:
            return self.cache.obtener(clave, funcion)
        return funcion()

    def invalidar_cache(self) -> None:
        """Vacia los resultados guardados."""
        self.cache.limpiar()

    def verificar_centralizacion_dev(self) -> dict[str, Any]:
        """Comprueba que los artefactos de desarrollo residan en .dev."""
        workflows = (
            list(DEV_GITHUB_WORKFLOWS_DIR.glob("*.yml"))
            if DEV_GITHUB_WORKFLOWS_DIR.is_dir()
            else []
        )
        return {
            "dev_dir_existe": DEV_DIR.is_dir(),
            "python_315_existe": self.python_exe.is_file(),
            "github_workflows_existe": DEV_GITHUB_WORKFLOWS_DIR.is_dir() and len(workflows) > 0,
            "total_workflows_dev": len(workflows),
            "vscode_config_existe": (VSCODE_DIR / "settings.json").is_file(),
            "pytest_ini_existe": DEV_PYTEST_INI.is_file(),
        }

    def verificar_paquetes_python(self) -> dict[str, Any]:
        """Comprueba modulos requeridos en el entorno Python activo."""
        estado_modulos: dict[str, bool] = {}
        for modulo in self.MODULOS_PYTHON:
            try:
                __import__(modulo)
                estado_modulos[modulo] = True
            except ImportError:
                estado_modulos[modulo] = False
        return {
            "interprete_actual": sys.executable,
            "es_local_dev": str(DEV_DIR) in sys.executable,
            "python_dev": self._verificador.obtener_version_python(),
            "modulos": estado_modulos,
        }

    def verificar_recursos_visor(self) -> dict[str, Any]:
        """Comprueba recursos requeridos para compilar y empaquetar el Visor 3D."""
        copia_dir = VISOR_HERRAMIENTAS_DIR / "CopiaDeSeguridad"
        return {
            "csproj_existe": VISOR_CSPROJ.is_file(),
            "godot_proy_existe": GODOT_PROJECT_FILE.is_file(),
            "escena_fijada_existe": ESCENA_CANONICA_VISOR.is_file(),
            "zip_godot_existe": (copia_dir / "constructor_godot.zip").is_file(),
            "zip_mundo_existe": (copia_dir / "actualizacion_v2.8.4.zip").is_file(),
        }

    def comprobar_todas_dependencias(self) -> dict[str, Any]:
        """Genera un informe integral del estado de todas las dependencias."""
        return {
            "dotnet": self._con_cache("dotnet", self._verificador.verificar_dotnet),
            "dlls_nativas": self._con_cache("dlls", self._verificador.verificar_dlls),
            "python": self._con_cache("python", self.verificar_paquetes_python),
            "centralizacion_dev": self._con_cache(
                "centralizacion", self.verificar_centralizacion_dev
            ),
            "recursos_visor": self._con_cache("visor", self.verificar_recursos_visor),
        }

    def formatear_informe_dependencias(self) -> str:
        """Genera texto formateado para la consola con el estado de dependencias."""
        datos = self.comprobar_todas_dependencias()
        lineas = [
            "=" * 76,
            "  VERIFICACIÓN DE DEPENDENCIAS DEL ECOSISTEMA (.dev)",
            "=" * 76,
        ]

        # 1. .NET SDK
        dn = datos["dotnet"]
        st_dn = "[OK]" if dn.get("disponible") and dn.get("compatible") else "[FALTA]"
        lineas.append("\n--- [1] COMPILADOR .NET ---")
        lineas.append(f"  {st_dn:<8} .NET SDK Versión: {dn['version']} ({dn.get('ruta', 'N/A')})")

        # 2. DLL nativas
        lineas.append("\n--- [2] BIBLIOTECAS CRIPTOGRÁFICAS NATIVAS (Zero Trust) ---")
        for dll in datos["dlls_nativas"]:
            st = "[OK]" if dll["disponible"] else "[FALTA]"
            lineas.append(f"  {st:<8} {dll['nombre']:<16} -> {dll['descripcion']}")

        # 3. Python
        py = datos["python"]
        py_dev = py["python_dev"]
        st_py = (
            "[OK]"
            if py_dev["disponible"] and py_dev["es_python_315"]
            else ("[AVISO]" if py_dev["disponible"] else "[FALTA]")
        )
        lineas.append("\n--- [3] ENTORNO PYTHON CANÓNICO (.dev/.python) ---")
        lineas.append(f"  {st_py:<8} Python canónico .dev : {py_dev['version']} ({py_dev['ruta']})")
        lineas.append(f"  Intérprete actual proceso : {py['interprete_actual']}")
        lineas.append(f"  Aislado en .dev           : {'Sí' if py['es_local_dev'] else 'No (sistema host)'}")
        for mod, ok in py["modulos"].items():
            st = "[OK]" if ok else "[FALTA]"
            lineas.append(f"  {st:<8} Módulo: {mod}")

        # 4. Centralizacion
        cd = datos["centralizacion_dev"]
        st_gh = "[OK]" if cd["github_workflows_existe"] else "[FALTA]"
        lineas.append("\n--- [4] ORGANIZACIÓN MODULAR Y CENTRALIZACIÓN (.dev) ---")
        lineas.append(f"  {st_gh:<8} Workflows GitHub (.dev/.github) : {cd['total_workflows_dev']} archivos .yml centralizados")
        lineas.append(f"  {'[OK]' if cd['pytest_ini_existe'] else '[FALTA]':<8} Config Pytest (.dev/pytest.ini)")
        lineas.append(f"  {'[OK]' if cd['vscode_config_existe'] else '[FALTA]':<8} Config VSCode (.dev/.vscode)")

        # 5. Recursos del Visor
        rc = datos["recursos_visor"]
        lineas.append("\n--- [5] RECURSOS DE CONSTRUCCIÓN VISOR 3D ---")
        lineas.append(f"  {'[OK]' if rc['csproj_existe'] else '[FALTA]':<8} Proyecto C# Visor3D.csproj")
        lineas.append(f"  {'[OK]' if rc['godot_proy_existe'] else '[FALTA]':<8} Proyecto Godot 3D project.godot")
        lineas.append(f"  {'[OK]' if rc['escena_fijada_existe'] else '[FALTA]':<8} Escena Principal res://WoldVirtual3DP2P.tscn")
        lineas.append(f"  {'[OK]' if rc['zip_godot_existe'] else '[AVISO]':<8} Paquete constructor_godot.zip")
        lineas.append(f"  {'[OK]' if rc['zip_mundo_existe'] else '[AVISO]':<8} Paquete actualizacion_v2.8.4.zip")

        lineas.append("\n" + "=" * 76)
        return "\n".join(lineas)


# ================================================================== funciones de modulo
def verificar_centralizacion_dev() -> dict[str, Any]:
    """Devuelve el estado de centralizacion de .dev."""
    return GestorDependenciasDev().verificar_centralizacion_dev()


def verificar_paquetes_python() -> dict[str, Any]:
    """Devuelve el estado de los modulos Python requeridos."""
    return GestorDependenciasDev().verificar_paquetes_python()


def verificar_recursos_visor() -> dict[str, Any]:
    """Devuelve el estado de los recursos del Visor 3D."""
    return GestorDependenciasDev().verificar_recursos_visor()


def comprobar_todas_dependencias() -> dict[str, Any]:
    """Devuelve el informe completo de dependencias en diccionario."""
    return GestorDependenciasDev().comprobar_todas_dependencias()


def formatear_informe_dependencias() -> str:
    """Devuelve el informe completo de dependencias en texto."""
    return GestorDependenciasDev().formatear_informe_dependencias()


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    print(GestorDependenciasDev().formatear_informe_dependencias())
