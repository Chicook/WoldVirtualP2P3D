"""
BLK8STM2 - Entorno Python aislado de .dev para el sistema STM.

Que hace:
  - Elige el Python activo con prioridad: .dev/.python > .dev/venv > 
    interprete actual (con aviso o bloqueo segun `estricto`).
  - Configura las variables de entorno del proceso para usar las rutas
    canonicas de .dev, el PATH y sys.path.
  - Trae pytest.ini a .dev/pytest.ini con salvaguardas Zero-Trust.

Estructura:
  - `EntornoPythonDev`: clase principal con funciones especificas:
    obtener_python_activo, obtener_pythonw_activo,
    configurar_variables_entorno, traer_pytest_ini.
  - `EntornoPythonDev.CacheEntorno`: clase anidada con la subrutina
    `obtener()`, que guarda resultados y evita repetir comprobaciones de
    disco (is_file, resolve) en llamadas seguidas.

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import os  # variables de entorno y PATH del proceso
import sys  # interprete actual y sys.path
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any, Callable  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent


def _layout() -> tuple[Path, Path, Path, Path, Path]:
    """Devuelve (raiz, sistema, tlldcd_src, python_dir, venv_dir)."""
    padre = _STMPY_DIR.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        tlldcd = _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"
        return (padre, padre, tlldcd, padre / "python" / "3.15", padre / "lucIA")
    sistema = padre.parent
    return (sistema.parents[3], sistema, sistema / "TLLDCD" / "src",
            sistema / ".dev" / ".python", sistema / ".dev" / "venv")


REPO_ROOT, _CONTRUCCION, TLLDCD_SRC, PYTHON_DIR, VENV_DIR = _layout()

# .dev
DEV_DIR: Path = _CONTRUCCION / ".dev"
PYTHON_EXE: Path = PYTHON_DIR / "python.exe"
PYTHONW_EXE: Path = PYTHON_DIR / "pythonw.exe"
VENV_PYTHON: Path = VENV_DIR / "Scripts" / "python.exe"
VENV_PYTHONW: Path = VENV_DIR / "Scripts" / "pythonw.exe"
PYTEST_CACHE_DIR: Path = DEV_DIR / ".pytest_cache"
RUFF_CACHE_DIR: Path = DEV_DIR / ".ruff_cache"
PYCACHE_DIR: Path = DEV_DIR / "pycache"
DEV_PYTEST_INI: Path = DEV_DIR / "pytest.ini"

# Proyecto
RFC_DIR: Path = _CONTRUCCION
PRY_DIR: Path = _CONTRUCCION / "SistemaPrincipal" / "PRY"
STM_RFC_DIR: Path = _CONTRUCCION / "STM_RFC" / "STM_RFPRMN"

CONTENIDO_PYTEST_INI: str = (
    "[pytest]\n"
    "cache_dir = .pytest_cache\n"
    "testpaths = tests ../STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src/tests ../STM_RFC/STM_RFPRMN/tests\n"
    "pythonpath = ../STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src ../STM_RFC/STM_RFPRMN ../../../../.. .\n"
    "python_files = test_*.py\n"
    "python_classes = Test*\n"
    "python_functions = test_*\n"
)

__all__ = [
    "DEV_DIR",
    "PYTHON_EXE",
    "VENV_PYTHON",
    "CONTENIDO_PYTEST_INI",
    "EntornoPythonDev",
    "obtener_python_activo",
    "obtener_pythonw_activo",
    "configurar_variables_entorno",
    "traer_pytest_ini",
]


# ================================================================== clase principal
class EntornoPythonDev:
    """Gestiona el Python aislado, las variables de entorno y pytest.ini de .dev.

    Funciones especificas:
      - `obtener_python_activo(estricto)`: ejecutable Python prioritario.
      - `obtener_pythonw_activo(estricto)`: ejecutable Python sin ventana.
      - `configurar_variables_entorno()`: aplica variables, PATH y sys.path.
      - `traer_pytest_ini()`: mueve pytest.ini de la raiz a .dev.
      - `asegurar_ruta_en_repositorio(ruta)`: valida que la ruta no salga
        de la raiz del repositorio.

    Clase anidada:
      - `CacheEntorno`: subrutina `obtener()` que guarda los resultados de
        las comprobaciones en disco para no repetirlas.
    """

    class CacheEntorno:
        """Guarda resultados de funciones para evitar repetir trabajo."""

        def __init__(self) -> None:
            self._valores: dict[Any, Any] = {}
            self.aciertos: int = 0
            self.fallos: int = 0

        def obtener(self, clave: Any, funcion: Callable[[], Any]) -> Any:
            """Devuelve el valor guardado o ejecuta `funcion()` y lo guarda."""
            if clave in self._valores:
                self.aciertos += 1
                return self._valores[clave]
            self.fallos += 1
            valor = funcion()
            self._valores[clave] = valor
            return valor

        def invalidar(self, clave: Any | None = None) -> None:
            """Borra una clave o toda la cache."""
            if clave is None:
                self._valores.clear()
            else:
                self._valores.pop(clave, None)

    def __init__(
        self,
        dev_dir: Path | str | None = None,
        repo_root: Path | str | None = None,
        salida_error: Any | None = None,
        usar_cache: bool = True,
    ) -> None:
        self.DEV_DIR = Path(dev_dir).resolve() if dev_dir is not None else DEV_DIR
        self.REPO_ROOT = Path(repo_root).resolve() if repo_root is not None else REPO_ROOT
        self.salida_error = salida_error if salida_error is not None else sys.stderr
        self.usar_cache = usar_cache
        self.cache = self.CacheEntorno()

    # -------------------------------------------------------------- utilidades
    def _con_cache(self, clave: Any, funcion: Callable[[], Any]) -> Any:
        """Usa la cache si esta activa; si no, ejecuta la funcion."""
        if self.usar_cache:
            return self.cache.obtener(clave, funcion)
        return funcion()

    def invalidar_cache(self) -> None:
        """Vacia los resultados guardados."""
        self.cache.invalidar()

    def asegurar_ruta_en_repositorio(self, ruta: Path | str) -> bool:
        """Comprueba que una ruta resuelta quede dentro de la raiz del repo."""
        try:
            candidata = Path(ruta).resolve()
            return candidata == self.REPO_ROOT or self.REPO_ROOT in candidata.parents
        except (OSError, RuntimeError, ValueError):
            return False

    # -------------------------------------------------------------- ejecutables
    def _resolver_python(self, estricto: bool) -> Path:
        """Aplica la prioridad .python > venv > interprete actual."""
        py_dir = PYTHON_DIR
        venv_py = VENV_PYTHON
        if (py_dir / "python.exe").is_file():
            return py_dir / "python.exe"
        if venv_py.is_file():
            return venv_py

        interp_actual = Path(sys.executable).resolve()
        repo_res = self.REPO_ROOT.resolve()
        es_contenido = repo_res in interp_actual.parents

        if estricto and not es_contenido:
            raise RuntimeError(
                f"[VIOLACIÓN DE AISLAMIENTO ZERO TRUST] Fallback a sys.executable bloqueado: "
                f"'{interp_actual}' reside fuera del entorno aislado '{repo_res}'. "
                f"Instale las dependencias en {PYTHON_DIR} o {VENV_DIR}."
            )
        if not es_contenido:
            print(
                f"[AVISO SEGURIDAD ENTORNO] Fallback temporal a sys.executable ({interp_actual}) fuera de la raiz. "
                f"Se recomienda utilizar el entorno aislado canónico en {self.DEV_DIR}.",
                file=self.salida_error,
            )
        return interp_actual

    def obtener_python_activo(self, estricto: bool = False) -> Path:
        """Devuelve el ejecutable de Python prioritario (.python > venv)."""
        return self._con_cache(
            ("python_activo", bool(estricto)),
            lambda: self._resolver_python(estricto),
        )

    def obtener_pythonw_activo(self, estricto: bool = False) -> Path:
        """Devuelve el ejecutable de Python sin ventana prioritario."""
        def _resolver() -> Path:
            py_dir = self.DEV_DIR / ".python"
            venv_scripts = self.DEV_DIR / "venv" / "Scripts"
            if (py_dir / "pythonw.exe").is_file():
                return py_dir / "pythonw.exe"
            if (venv_scripts / "pythonw.exe").is_file():
                return venv_scripts / "pythonw.exe"
            if (py_dir / "python.exe").is_file():
                return py_dir / "python.exe"
            return self._resolver_python(estricto)

        return self._con_cache(("pythonw_activo", bool(estricto)), _resolver)

    # -------------------------------------------------------------- entorno
    def configurar_variables_entorno(self) -> dict[str, str]:
        """Configura las variables de entorno del proceso hacia las rutas de .dev."""
        dev_dir = self.DEV_DIR
        python_dir = dev_dir / ".python"
        venv_dir = dev_dir / "venv"
        pytest_cache = dev_dir / ".pytest_cache"
        ruff_cache = dev_dir / ".ruff_cache"
        pycache = dev_dir / "pycache"

        for carpeta in (dev_dir, pytest_cache, ruff_cache, pycache):
            carpeta.mkdir(parents=True, exist_ok=True)

        py_activo = self.obtener_python_activo()

        nuevos_valores = {
            "VIRTUAL_ENV": str(venv_dir),
            "PYTHONHOME": str(python_dir),
            "WVP_PYTHON": str(py_activo),
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",  # Evita errores de registro/seguridad en Windows
            "PYTEST_CACHE_DIR": str(pytest_cache),
            "RUFF_CACHE_DIR": str(ruff_cache),
            # Todo bytecode compilado del ecosistema se escribe en .dev/pycache
            "PYTHONPYCACHEPREFIX": str(pycache),
            "RFPRMN_RFC_DIR": str(RFC_DIR),
            "RFPRMN_PRY_DIR": str(PRY_DIR),
            "WVP_DEV_DIR": str(dev_dir),
            "WVP_SRC": str(TLLDCD_SRC),
        }
        os.environ.update(nuevos_valores)

        # Anadir .python y Scripts del venv al PATH del proceso actual.
        py_dir = str(python_dir)
        scripts_dir = str(venv_dir / "Scripts")
        path_actual = os.environ.get("PATH", "")
        elementos_path = [py_dir, scripts_dir] + [
            p for p in path_actual.split(os.pathsep) if p not in (py_dir, scripts_dir)
        ]
        os.environ["PATH"] = os.pathsep.join(elementos_path)

        # Inyectar rutas en sys.path.
        for p in (str(TLLDCD_SRC), str(STM_RFC_DIR), str(dev_dir)):
            if p not in sys.path:
                sys.path.insert(0, p)

        return nuevos_valores

    # -------------------------------------------------------------- pytest.ini
    def traer_pytest_ini(self) -> bool:
        """Trae pytest.ini de la raiz del repositorio a .dev/pytest.ini."""
        ini_raiz = (self.REPO_ROOT / "pytest.ini").resolve()
        ini_dev = (self.DEV_DIR / "pytest.ini").resolve()

        # Validar que ambas rutas pertenezcan de forma estricta a REPO_ROOT.
        if not (
            self.asegurar_ruta_en_repositorio(ini_raiz)
            and self.asegurar_ruta_en_repositorio(ini_dev)
        ):
            raise PermissionError(
                "[VIOLACIÓN DE FRONTERA] Ruta de pytest.ini inválida o fuera del repositorio."
            )

        movido = False
        if ini_raiz.is_file():
            # Salvaguarda: verificar que no sea un enlace simbolico que apunte fuera.
            if ini_raiz.is_symlink():
                try:
                    ini_raiz.unlink()
                    movido = True
                except OSError as err:
                    print(f"[AVISO] Error al eliminar symlink pytest.ini: {err}")
            else:
                try:
                    ini_dev.parent.mkdir(parents=True, exist_ok=True)
                    ini_dev.write_text(CONTENIDO_PYTEST_INI, encoding="utf-8")
                    ini_raiz.unlink()
                    movido = True
                    print(f"[OK] pytest.ini traído a: {ini_dev}")
                    print(f"[OK] Archivo suelto eliminado de la raíz: {ini_raiz}")
                except OSError as err:
                    print(f"[AVISO] Error al mover pytest.ini de raíz a .dev: {err}")
        elif not ini_dev.is_file():
            ini_dev.parent.mkdir(parents=True, exist_ok=True)
            ini_dev.write_text(CONTENIDO_PYTEST_INI, encoding="utf-8")
            movido = True
            print(f"[OK] pytest.ini inicializado en: {ini_dev}")

        return movido


# ================================================================== funciones de modulo
def obtener_python_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python prioritario (.python > venv)."""
    return EntornoPythonDev().obtener_python_activo(estricto=estricto)


def obtener_pythonw_activo(estricto: bool = False) -> Path:
    """Devuelve el ejecutable de Python sin ventana prioritario."""
    return EntornoPythonDev().obtener_pythonw_activo(estricto=estricto)


def configurar_variables_entorno() -> dict[str, str]:
    """Configura las variables de entorno del proceso hacia .dev."""
    return EntornoPythonDev().configurar_variables_entorno()


def traer_pytest_ini() -> bool:
    """Trae pytest.ini de la raiz del repositorio a .dev/pytest.ini."""
    return EntornoPythonDev().traer_pytest_ini()


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    print(EntornoPythonDev().obtener_python_activo())
