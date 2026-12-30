"""
BLK6STM2 - Verificador de requisitos del sistema (Zero Trust) del sistema STM.

Que hace:
  - Comprueba la disponibilidad de las DLL nativas de Windows que necesita
    Zero Trust (DPAPI, CNG/TPM, BCrypt, TBS, kernel32).
  - Comprueba si el SDK de .NET esta instalado, su version y si es 8 o mayor.
  - Inspecciona el interprete canonico .dev/.python y su version.

Estructura:
  - `VerificadorRequisitos`: clase principal con funciones claras por area
    (verificar_dlls, verificar_dotnet, obtener_version_python, verificar_todo).
  - `VerificadorRequisitos.EjecutorComandos`: clase anidada con la subrutina
    `version()`, que cachea el resultado por ejecutable y argumentos para no
    lanzar el mismo subproceso mas de una vez.

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import ctypes  # carga las DLL nativas de Windows
import os  # variables de entorno para localizar dotnet
import shutil  # busca dotnet en el PATH
import subprocess  # consulta la version de dotnet y de python
from pathlib import Path  # rutas del proyecto
from typing import Any  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name in ("stm1", "stm2") else _BASE
def _layout() -> tuple[Path, Path, Path]:
    """Devuelve (raiz, sistema, python_exe) segun la ubicacion real del proyecto."""
    padre = _RAIZ.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        return padre, padre, padre / "python" / "3.15" / "python.exe"
    sistema = padre.parent
    return sistema.parents[3], sistema, sistema / ".dev" / ".python" / "python.exe"


REPO_ROOT, _CONTRUCCION, PYTHON_EXE = _layout()

# Version que se espera del interprete canonico (Python 3.15.x).
VERSION_PYTHON_ESPERADA: str = "Python 3.15"


def localizar_dotnet() -> Path | None:
    """Localiza el ejecutable de dotnet en el PATH o en rutas habituales."""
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
    candidatos.extend(
        Path(f"{unidad}:/Program Files/dotnet/dotnet.exe") for unidad in "CDEFGH"
    )
    return next((ruta for ruta in candidatos if ruta.is_file()), None)


__all__ = [
    "REPO_ROOT",
    "PYTHON_EXE",
    "VERSION_PYTHON_ESPERADA",
    "localizar_dotnet",
    "VerificadorRequisitos",
    "verificar_dlls_nativas",
    "verificar_dotnet_sdk",
    "obtener_version_python_dev",
]


# ================================================================== clase principal
class VerificadorRequisitos:
    """Verifica los requisitos del sistema para Zero Trust.

    Funciones especificas:
      - `verificar_dlls()`: una entrada por DLL esperada.
      - `verificar_dotnet()`: disponibilidad, version y compatibilidad 8+.
      - `obtener_version_python()`: estado del Python canonico de .dev.
      - `verificar_todo()`: reune los tres informes en un diccionario.

    Clase anidada:
      - `EjecutorComandos`: subrutina `version()` con cache por comando.
    """

    # (nombre de DLL, descripcion) requeridas por Zero Trust.
    DLLS_ESPERADAS: tuple[tuple[str, str], ...] = (
        ("Crypt32.dll", "DPAPI Data Protection API"),
        ("ncrypt.dll", "CNG Key Storage Provider / TPM 2.0"),
        ("bcrypt.dll", "BCrypt Cryptographic Primitives"),
        ("tbs.dll", "TPM Base Services (Hardware NV)"),
        ("kernel32.dll", "Deteccion de Depurador y Memory Guards"),
    )

    class EjecutorComandos:
        """Ejecuta comandos de version y cachea el resultado.

        La subrutina `version()` guarda la salida por ejecutable y argumentos,
        de modo que consultar dos veces la misma version no lanza otro proceso.
        """

        def __init__(self) -> None:
            self._cache: dict[tuple[str, str], tuple[int, str]] = {}

        def version(
            self,
            ejecutable: Path | str,
            argumento: str = "--version",
            cwd: Path | str | None = None,
            timeout: float = 5.0,
        ) -> tuple[bool, str, str]:
            """Devuelve (ok, salida, error) de `ejecutable --version` (con cache)."""
            clave = (str(ejecutable), argumento)
            if clave in self._cache:
                codigo, salida = self._cache[clave]
                return codigo == 0, salida, ""
            try:
                res = subprocess.run(
                    [str(ejecutable), argumento],
                    cwd=str(cwd) if cwd is not None else None,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    check=False,
                )
                salida = (res.stdout or res.stderr or "").strip()
                codigo = int(res.returncode)
            except Exception as error:
                return False, "", str(error)
            self._cache[clave] = (codigo, salida)
            return codigo == 0, salida, ""

    def __init__(
        self,
        python_exe: Path | None = None,
        repo_root: Path | None = None,
        version_python_esperada: str = VERSION_PYTHON_ESPERADA,
    ) -> None:
        self.python_exe = Path(python_exe) if python_exe is not None else PYTHON_EXE
        self.repo_root = Path(repo_root) if repo_root is not None else REPO_ROOT
        self.version_python_esperada = version_python_esperada
        self.ejecutor = self.EjecutorComandos()
        self._dlls_cargadas: dict[str, bool] = {}

    def _dll_disponible(self, nombre: str) -> bool:
        """Carga una DLL una sola vez y guarda si esta disponible."""
        if nombre in self._dlls_cargadas:
            return self._dlls_cargadas[nombre]
        disponible = False
        try:
            windll = getattr(ctypes, "windll", None)
            if windll is not None:
                handle = windll.kernel32.LoadLibraryW(nombre)
                disponible = bool(handle)
        except Exception:
            disponible = False
        self._dlls_cargadas[nombre] = disponible
        return disponible

    def verificar_dlls(self) -> list[dict[str, Any]]:
        """Comprueba la disponibilidad de las DLL nativas de Zero Trust."""
        return [
            {
                "nombre": nombre,
                "descripcion": descripcion,
                "disponible": self._dll_disponible(nombre),
            }
            for nombre, descripcion in self.DLLS_ESPERADAS
        ]

    def verificar_dotnet(self) -> dict[str, Any]:
        """Comprueba si el SDK de .NET existe, su version y compatibilidad."""
        dotnet_exe = localizar_dotnet()
        if dotnet_exe is None:
            return {"disponible": False, "version": "No instalado", "ruta": None}
        # Se consulta desde la raiz para no heredar pins de subdirectorios.
        ok, salida, error = self.ejecutor.version(dotnet_exe, cwd=self.repo_root)
        if error:
            return {"disponible": False, "version": error, "ruta": str(dotnet_exe)}
        version = salida if ok else "Error al consultar"
        mayor = version.split(".", 1)[0]
        compatible = ok and mayor.isdigit() and int(mayor) >= 8
        return {
            "disponible": True,
            "version": version,
            "compatible": compatible,
            "ruta": str(dotnet_exe),
        }

    def obtener_version_python(self) -> dict[str, Any]:
        """Inspecciona y valida el interprete canonico de .dev."""
        if not self.python_exe.is_file():
            return {
                "disponible": False,
                "version": "No encontrado",
                "ruta": str(self.python_exe),
                "es_python_315": False,
            }
        ok, salida, error = self.ejecutor.version(self.python_exe)
        if error:
            return {
                "disponible": False,
                "version": error,
                "ruta": str(self.python_exe),
                "es_python_315": False,
            }
        return {
            "disponible": True,
            "version": salida,
            "ruta": str(self.python_exe),
            "es_python_315": ok and salida.startswith(self.version_python_esperada),
        }

    def verificar_todo(self) -> dict[str, Any]:
        """Reune los tres informes en un solo diccionario."""
        return {
            "dlls": self.verificar_dlls(),
            "dotnet": self.verificar_dotnet(),
            "python": self.obtener_version_python(),
        }


# ================================================================== funciones de modulo
# Atajos equivalentes a las funciones originales del modulo.
def verificar_dlls_nativas() -> list[dict[str, Any]]:
    """Devuelve el estado de las DLL nativas de Zero Trust."""
    return VerificadorRequisitos().verificar_dlls()


def verificar_dotnet_sdk() -> dict[str, Any]:
    """Devuelve el estado del SDK de .NET."""
    return VerificadorRequisitos().verificar_dotnet()


def obtener_version_python_dev() -> dict[str, Any]:
    """Devuelve el estado del interprete canonico de .dev."""
    return VerificadorRequisitos().obtener_version_python()


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    import json

    print(json.dumps(VerificadorRequisitos().verificar_todo(), indent=2, ensure_ascii=False))
