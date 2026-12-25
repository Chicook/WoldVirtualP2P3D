"""Empaqueta el runtime privado de LucIA y su manifiesto SHA-256."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile


CONSTRUCCION = Path(__file__).resolve().parents[2]
PYTHON_BASE = CONSTRUCCION / ".dev" / ".python"
CEREBRO_BASE = (
    CONSTRUCCION / "TLLDCD" / "src" / "MTBGT" / "WoldVirtualP2P3D"
    / "lucia3D" / "GLTF_lucIA" / "celebro_3D"
)
SALIDA = Path(__file__).resolve().with_name("lucia_runtime.zip")
VERSION = "2.9.2"
ABI = "cp315-win_amd64"

PYTHON_RAIZ = (
    "python.exe", "pythonw.exe", "python315.dll", "python3.dll", "LICENSE.txt",
)
# Únicamente estos directorios, módulos y extensiones de site-packages.
SITE_DIRECTORIOS = (
    "numpy", "numpy.libs", "scipy", "scipy.libs", "_soundfile_data",
    "cffi", "pycparser", "pedalboard", "pedalboard_native", "gtts",
    "comtypes", "requests", "click", "colorama", "charset_normalizer",
    "idna", "urllib3", "certifi",
)
SITE_MODULOS = ("soundfile.py", "_soundfile.py", "typing_extensions.py")
SITE_BINARIOS = ("_cffi_backend*.pyd", "pedalboard_native*.pyd")
DISTRIBUCIONES = (
    "numpy", "scipy", "soundfile", "cffi", "pycparser", "pedalboard",
    "gtts", "comtypes", "requests", "click", "colorama",
    "charset_normalizer", "idna", "urllib3", "certifi", "typing_extensions",
)
CEREBRO_ARCHIVOS = (
    "puente_3D/servidor_lucia.py",
    "puente_3D/voz_lucia.py",
    "nucleo/__init__.py",
    "nucleo/orquestador_lucia.py",
    "STM_BKCH/__init__.py",
    "STM_BKCH/compat_local.py",
    "STM_CH/__init__.py",
    "STM_CH/rutas.py",
    "sub_sistemas/__init__.py",
    "sub_sistemas/accesores.py",
    "sub_sistemas/RPLC.py",
    "sub_sistemas/memoria_sesion.py",
    "sub_sistemas/rubrica.py",
    "sub_sistemas/voice_helpers.py",
)

OMITIR_DIRECTORIOS = {
    "test", "tests", "__pycache__", "cache", "caches", ".cache",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git",
    "idlelib", "tkinter", "ensurepip", "site-packages", "turtledemo",
    "benchmarks", "examples", "_examples", "models", "modelos",
    "user_data", "userdata", "profiles", "logs",
}
# Se conservan los helpers de runtime numpy.testing y scipy._lib._testutils:
# no son las suites tests/ y algunos módulos los importan al arrancar.
EXTENSIONES_RUNTIME = {".py", ".pyi", ".pyd", ".dll"}
RECURSOS_SITE = {
    "certifi/cacert.pem",
    "scipy/stats/_sobol_direction_numbers.npz",  # tabla numérica, no modelo
    "urllib3/contrib/emscripten/emscripten_fetch_worker.js",
}
EXTENSIONES_STDLIB = {".py", ".pyi", ".js", ".css", ".html", ".png", ".rst"}
VENV_RECURSOS = {
    "venv/scripts/common/activate", "venv/scripts/common/activate.fish",
    "venv/scripts/common/Activate.ps1", "venv/scripts/posix/activate.csh",
    "venv/scripts/nt/activate.bat", "venv/scripts/nt/deactivate.bat",
    "venv/scripts/nt/venvlauncher.exe", "venv/scripts/nt/venvwlauncher.exe",
}

# Importa el empaquetador del modulo STM BLK1STM3 (clase EmpaquetadorRuntimeLucIA).
import importlib.util as _importlib_util

_RUTA_BLK1STM3 = (
    Path(__file__).resolve().parents[2]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK1STM3.py"
)


def _cargar_blk1stm3():
    """Carga stm3/BLK1STM3.py por ruta de archivo y lo registra en sys.modules."""
    import sys

    clave = "_stm_blk1stm3"
    if clave in sys.modules:
        return sys.modules[clave]
    spec = _importlib_util.spec_from_file_location(clave, _RUTA_BLK1STM3)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK1STM3}")
    modulo = _importlib_util.module_from_spec(spec)
    sys.modules[clave] = modulo
    spec.loader.exec_module(modulo)
    return modulo


_empaquetador = _cargar_blk1stm3().EmpaquetadorRuntimeLucIA(
    python_base=PYTHON_BASE,
    cerebro_base=CEREBRO_BASE,
    salida=SALIDA,
    version=VERSION,
    abi=ABI,
)


def licencia(ruta: Path) -> bool:
    """True si alguna parte de la ruta es de licencia/copyright."""
    return _empaquetador.licencia(ruta)


def release(ruta: Path) -> bool:
    """True si el archivo es valido para publicar en el ZIP de release."""
    return _empaquetador.release(ruta)


def comprobar_ruta(ruta: Path, base: Path) -> None:
    """No seguir symlinks/junctions ni empaquetar contenido fuera de la fuente."""
    _empaquetador.comprobar_ruta(ruta, base)


def recorrer(directorio: Path, base: Path):
    """Recorre el directorio en orden estable y devuelve archivos release."""
    yield from _empaquetador.recorrer(directorio, base)


def seleccionar() -> dict[str, Path]:
    """Devuelve {nombre_entrada_zip: ruta_fuente} ordenado."""
    return _empaquetador.seleccionar()


def escribir(zip_salida: zipfile.ZipFile, nombre: str, contenido: bytes) -> None:
    """Escribe una entrada del ZIP con fecha y permisos fijos."""
    _empaquetador.escribir(zip_salida, nombre, contenido)

def main() -> None:
    archivos = seleccionar()
    manifiesto = {
        "schema_version": 1,
        "version": VERSION,
        "python_abi": ABI,
        "hash_algorithm": "SHA256",
        "files": [],
    }
    temporal: Path | None = None
    try:
        # Publicación atómica: un fallo no sustituye el ZIP anterior.
        with tempfile.NamedTemporaryFile(
            dir=SALIDA.parent, prefix="lucia_runtime_", suffix=".tmp", delete=False,
        ) as fichero:
            temporal = Path(fichero.name)
        with zipfile.ZipFile(temporal, "w", allowZip64=True) as paquete:
            for nombre, fuente in archivos.items():
                contenido = fuente.read_bytes()
                escribir(paquete, nombre, contenido)
                manifiesto["files"].append({
                    "path": nombre,
                    "size": len(contenido),
                    "sha256": hashlib.sha256(contenido).hexdigest(),
                })
            escribir(paquete, "manifest.json", (
                json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n"
            ).encode("utf-8"))
        with zipfile.ZipFile(temporal, "r") as paquete:
            if paquete.namelist() != [*archivos, "manifest.json"]:
                raise ValueError("El ZIP no coincide con la allowlist seleccionada")
            for entrada in manifiesto["files"]:
                contenido = paquete.read(entrada["path"])
                if (len(contenido) != entrada["size"]
                        or hashlib.sha256(contenido).hexdigest() != entrada["sha256"]):
                    raise ValueError(f"Verificación SHA256 fallida: {entrada['path']}")
        os.replace(temporal, SALIDA)
        temporal = None
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)

    total = sum(entrada["size"] for entrada in manifiesto["files"])
    print(f"Creado: {SALIDA}")
    print(f"v{VERSION} / {ABI}: {len(archivos)} archivos + manifest.json")
    print(f"Sin comprimir: {total / 1024**2:.2f} MiB; ZIP: {SALIDA.stat().st_size / 1024**2:.2f} MiB")
    print("Site-packages: " + ", ".join(sorted({
        nombre.split("/")[3] for nombre in archivos
        if nombre.startswith("python/Lib/site-packages/")
    })))
    print(f"Cerebro canónico: {len(CEREBRO_ARCHIVOS)} archivos .py; sin modelos ni datos de usuario")

if __name__ == "__main__":
    main()