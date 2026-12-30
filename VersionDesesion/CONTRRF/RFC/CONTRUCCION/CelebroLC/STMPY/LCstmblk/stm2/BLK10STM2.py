"""
BLK10STM2 - Configuracion portable de VS Code en .dev/.vscode.

Que hace:
  - Escribe .dev/.vscode/settings.json con rutas portables (${workspaceFolder}).
  - Escribe .dev/.vscode/launch.json con tres configuraciones de depuracion:
    RFPRMN (Fachada .dev), Gestor Entorno (.dev) y Pytest (.dev).

Estructura:
  - `ActualizadorVSCode`: clase principal con funciones especificas:
    construir_settings, construir_launch, actualizar_vscode_config.
  - `ActualizadorVSCode.EscritorEficiente`: clase anidada con subrutinas
    que hacen el trabajo mas rapido:
      * `escribir_si_cambia()`: serializa una sola vez y no escribe el
        archivo si el contenido ya es igual (evita escrituras y recarga
        innecesaria del editor).
      * `_registrar()` / `cerrar_registro()`: guarda un registro en ctrmd
        solo en tiempo de ejecucion y lo borra al cerrar el proceso.

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import atexit  # borrado del registro al cerrar el proceso
import json  # serializacion de la configuracion
from datetime import datetime  # marca de tiempo del registro
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent
_CONTRUCCION = (_STMPY_DIR.parent
                if ((_STMPY_DIR.parent / ".dev").is_dir()
                    or (_STMPY_DIR.parent / "python").is_dir())
                else _STMPY_DIR.parent.parent)
DEV_DIR: Path = _CONTRUCCION / ".dev"
VSCODE_DIR: Path = DEV_DIR / ".vscode"

# Carpeta de artefactos de runtime del STM.
CTRMD_DIR: Path = _STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"
NOMBRE_REGISTRO: str = "vscode_config.txt"

__all__ = [
    "DEV_DIR",
    "VSCODE_DIR",
    "ActualizadorVSCode",
    "actualizar_vscode_config",
]


# ================================================================== clase principal
class ActualizadorVSCode:
    """Actualiza settings.json y launch.json portables de .dev/.vscode.

    Funciones especificas:
      - `construir_settings()`: devuelve el diccionario de settings.json.
      - `construir_launch()`: devuelve el diccionario de launch.json.
      - `actualizar_vscode_config()`: escribe ambos archivos y devuelve la
        ruta de settings.json.
      - `cerrar_registro()`: borra el registro temporal de ctrmd.

    Clase anidada:
      - `EscritorEficiente`: subrutinas `escribir_si_cambia()` y
        `_registrar()` para escribir menos y registrar en ctrmd.
    """

    class EscritorEficiente:
        """Escribe JSON solo si cambio y registra en ctrmd durante la ejecucion."""

        def __init__(self, carpeta_ctrmd: Path, nombre_registro: str = NOMBRE_REGISTRO) -> None:
            self.carpeta_ctrmd = Path(carpeta_ctrmd)
            self.ruta_registro = self.carpeta_ctrmd / nombre_registro
            self._registro_activo = False
            self._textos: dict[Path, str] = {}
            self.escrituras: int = 0
            self.omitidas: int = 0

        # ------------------------------------------------ registro en ctrmd
        def _registrar(self, lineas: list[str]) -> None:
            """Abre el registro de ctrmd si hace falta y anade las lineas."""
            if not self._registro_activo:
                self.carpeta_ctrmd.mkdir(parents=True, exist_ok=True)
                atexit.register(self.cerrar_registro)
                self._registro_activo = True
            hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.ruta_registro.open("a", encoding="utf-8") as archivo:
                for linea in lineas:
                    archivo.write(f"[{hora}] {linea}\n")

        def cerrar_registro(self) -> None:
            """Borra el registro creado por este modulo al cerrar la sesion."""
            if self._registro_activo:
                try:
                    self.ruta_registro.unlink(missing_ok=True)
                except OSError:
                    pass
                self._registro_activo = False

        # ------------------------------------------------ escritura eficiente
        def escribir_si_cambia(self, ruta: Path, datos: dict[str, Any]) -> bool:
            """Escribe `datos` como JSON solo si el texto cambia respecto al disco."""
            ruta = Path(ruta)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            texto = json.dumps(datos, indent=4, ensure_ascii=False)
            anterior = self._textos.get(ruta)
            if anterior is None and ruta.is_file():
                try:
                    anterior = ruta.read_text(encoding="utf-8")
                except OSError:
                    anterior = None
            if anterior == texto:
                self.omitidas += 1
                self._textos[ruta] = texto
                self._registrar([f"[IGUAL] {ruta.name} sin cambios"])
                return False
            ruta.write_text(texto, encoding="utf-8")
            self._textos[ruta] = texto
            self.escrituras += 1
            self._registrar([f"[ESCRITO] {ruta.name} actualizado"])
            return True

        def invalidar_cache(self) -> None:
            """Vacia los textos guardados en memoria."""
            self._textos.clear()

    def __init__(
        self,
        vscode_dir: Path | str | None = None,
        carpeta_ctrmd: Path | str | None = None,
    ) -> None:
        self.VSCODE_DIR = Path(vscode_dir) if vscode_dir is not None else VSCODE_DIR
        carpeta = Path(carpeta_ctrmd) if carpeta_ctrmd is not None else CTRMD_DIR
        self.escritor = self.EscritorEficiente(carpeta)

    # -------------------------------------------------------------- configuraciones
    def construir_settings(self) -> dict[str, Any]:
        """Devuelve la configuracion portable para .dev/.vscode/settings.json."""
        extra_paths = [
            "${workspaceFolder}/../STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src",
            "${workspaceFolder}/../STM_RFC/STM_RFPRMN",
            "${workspaceFolder}",
            "${workspaceFolder}/..",
        ]
        return {
            "python.defaultInterpreterPath": "${workspaceFolder}/../python/3.15/python.exe",
            "python.pythonPath": "${workspaceFolder}/../python/3.15/python.exe",
            "python-envs.defaultEnvManager": "ms-python.python:system",
            "python.analysis.extraPaths": list(extra_paths),
            "python.autoComplete.extraPaths": list(extra_paths),
            "python.testing.pytestEnabled": True,
            "python.testing.unittestEnabled": False,
            "python.testing.pytestArgs": [
                "-c", "${workspaceFolder}/pytest.ini",
                "-o", "cache_dir=${workspaceFolder}/.pytest_cache",
            ],
            # Motor C# (Roslyn) para el visor WPF. El workspace se ancla en .dev, pero
            # la solucion vive en el arbol de fuentes del visor; se apunta a la .sln
            # para que el servidor de lenguaje cargue el modelo de proyecto completo
            # (incluidos los <Compile Include> de modulos hermanos) y no reporte
            # falsos positivos CS0103/CS0234 por tipos que si existen en disco.
            "dotnet.defaultSolution": "${workspaceFolder}/../STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src/VSC#/Visor3Ddesarrollo/Visor3D.sln",
            "terminal.integrated.env.windows": {
                "PYTHONHOME": "${workspaceFolder}/../python/3.15",
                "WVP_PYTHON": "${workspaceFolder}/../python/3.15/python.exe",
                "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
                "PYTEST_CACHE_DIR": "${workspaceFolder}/.pytest_cache",
                "RUFF_CACHE_DIR": "${workspaceFolder}/.ruff_cache",
                "PYTHONPYCACHEPREFIX": "${workspaceFolder}/pycache",
                "RFPRMN_RFC_DIR": "${workspaceFolder}/..",
                "RFPRMN_PRY_DIR": "${workspaceFolder}/../SistemaPrincipal/PRY",
            },
        }

    def construir_launch(self) -> dict[str, Any]:
        """Devuelve la configuracion portable para .dev/.vscode/launch.json."""
        python = "${workspaceFolder}/../python/3.15/python.exe"
        return {
            "version": "0.2.0",
            "configurations": [
                {
                    "name": "RFPRMN (Fachada .dev)",
                    "type": "debugpy",
                    "request": "launch",
                    "program": "${workspaceFolder}/../STM_RFC/STM_RFPRMN/RFPRMN.py",
                    "python": python,
                    "args": ["--arranque"],
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}/../STM_RFC/STM_RFPRMN",
                },
                {
                    "name": "Gestor Entorno (.dev)",
                    "type": "debugpy",
                    "request": "launch",
                    "program": "${workspaceFolder}/gestor_entorno.py",
                    "python": python,
                    "args": ["sincronizar"],
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                },
                {
                    "name": "Pytest (.dev)",
                    "type": "debugpy",
                    "request": "launch",
                    "module": "pytest",
                    "python": python,
                    "args": ["-c", "${workspaceFolder}/pytest.ini", "-o", "cache_dir=${workspaceFolder}/.pytest_cache"],
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                },
            ],
        }

    # -------------------------------------------------------------- funcion principal
    def actualizar_vscode_config(self) -> Path:
        """Actualiza settings.json y launch.json y devuelve la ruta de settings.json."""
        self.VSCODE_DIR.mkdir(parents=True, exist_ok=True)
        settings_file = self.VSCODE_DIR / "settings.json"
        launch_file = self.VSCODE_DIR / "launch.json"
        self.escritor.escribir_si_cambia(settings_file, self.construir_settings())
        self.escritor.escribir_si_cambia(launch_file, self.construir_launch())
        return settings_file

    def cerrar_registro(self) -> None:
        """Borra el registro temporal de ctrmd."""
        self.escritor.cerrar_registro()


# ================================================================== funciones de modulo
def actualizar_vscode_config() -> Path:
    """Actualiza settings.json y launch.json portables de .dev/.vscode."""
    return ActualizadorVSCode().actualizar_vscode_config()


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    print(ActualizadorVSCode().actualizar_vscode_config())
