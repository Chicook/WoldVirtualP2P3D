"""
BLK1STM3 - Empaquetador del runtime privado de LucIA y su manifiesto SHA-256.

Que hace:
  - Selecciona de forma estricta los archivos de release del runtime:
    Python base (.python), stdlib, paquetes permitidos de site-packages,
    sus dist-info y los archivos .py del cerebro canonico (celebro_3D).
  - Comprueba rutas (sin symlinks/junctions ni rutas fuera de la base).
  - Crea un ZIP reproducible (fecha y orden fijos) con manifest.json
    (version, ABI y SHA-256 de cada archivo) y lo publica de forma atomica.

Estructura:
  - `EmpaquetadorRuntimeLucIA`: clase principal con funciones especificas:
    licencia, release, comprobar_ruta, recorrer, seleccionar, escribir,
    empaquetar y ejecutar.
  - `EmpaquetadorRuntimeLucIA.CacheComprobaciones`: clase anidada con la
    subrutina `obtener()`, que guarda el resultado de licencia() y release()
    para no repetir regex ni recorrer la ruta de cada archivo mas de una vez.

Se puede importar sin ejecutar nada: solo define clases, constantes y
funciones. Uso: python stm3/BLK1STM3.py
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import hashlib  # SHA-256 de cada archivo del manifiesto
import json  # manifiesto JSON dentro del ZIP
import os  # reemplazo atomico del ZIP final
import re  # etiqueta ABI y nombre de distribucion normalizado
import tempfile  # ZIP temporal antes de publicar
import zipfile  # escritura y verificacion del ZIP
from pathlib import Path  # rutas de archivos y carpetas
from typing import Any, Callable, Iterator  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent


def _layout() -> tuple[Path, Path, Path]:
    """Devuelve (sistema, tlldcd_src, python_base)."""
    padre = _STMPY_DIR.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        return (padre,
                _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
                padre / "python" / "3.15")
    sistema = padre.parent
    return sistema, sistema / "TLLDCD" / "src", sistema / ".dev" / ".python"


_CONSTRUCCION, _TLLDCD_SRC, PYTHON_BASE = _layout()
CEREBRO_BASE: Path = (
    _TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D"
    / "lucia3D" / "GLTF_lucIA" / "celebro_3D"
)
SALIDA: Path = _BASE / "lucia_runtime.zip"
VERSION: str = "2.9.2"
ABI: str = "cp315-win_amd64"

# Archivos de la raiz del Python base.
PYTHON_RAIZ = (
    "python.exe", "pythonw.exe", "python315.dll", "python3.dll", "LICENSE.txt",
)
# Unicamente estos directorios, modulos y extensiones de site-packages.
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
# no son las suites tests/ y algunos modulos los importan al arrancar.
EXTENSIONES_RUNTIME = {".py", ".pyi", ".pyd", ".dll"}
RECURSOS_SITE = {
    "certifi/cacert.pem",
    "scipy/stats/_sobol_direction_numbers.npz",  # tabla numerica, no modelo
    "urllib3/contrib/emscripten/emscripten_fetch_worker.js",
}
EXTENSIONES_STDLIB = {".py", ".pyi", ".js", ".css", ".html", ".png", ".rst"}
VENV_RECURSOS = {
    "venv/scripts/common/activate", "venv/scripts/common/activate.fish",
    "venv/scripts/common/Activate.ps1", "venv/scripts/posix/activate.csh",
    "venv/scripts/nt/activate.bat", "venv/scripts/nt/deactivate.bat",
    "venv/scripts/nt/venvlauncher.exe", "venv/scripts/nt/venvwlauncher.exe",
}
REQUERIDOS_RUNTIME = (
    "python/Lib/os.py", "python/Lib/encodings/__init__.py",
    "python/Lib/site.py", "python/DLLs/_socket.pyd", "python/DLLs/_ssl.pyd",
    "python/DLLs/_ctypes.pyd", "python/DLLs/libssl-3.dll",
    "python/DLLs/libcrypto-3.dll", "python/DLLs/libffi-8.dll",
    "python/Lib/site-packages/certifi/cacert.pem",
)

__all__ = [
    "PYTHON_BASE",
    "CEREBRO_BASE",
    "SALIDA",
    "VERSION",
    "ABI",
    "EmpaquetadorRuntimeLucIA",
    "licencia",
    "release",
    "comprobar_ruta",
    "recorrer",
    "seleccionar",
    "escribir",
    "main",
]


# ================================================================== clase principal
class EmpaquetadorRuntimeLucIA:
    """Empaqueta el runtime privado de LucIA en un ZIP reproducible.

    Funciones especificas:
      - `licencia(ruta)`: True si alguna parte de la ruta es de licencia.
      - `release(ruta)`: True si el archivo es valido para release (ABI,
        sin depuracion, sin tests).
      - `comprobar_ruta(ruta, base)`: rechaza symlinks, junctions y rutas
        fuera de la base.
      - `recorrer(directorio, base)`: recorre en orden estable y devuelve
        los archivos de release.
      - `seleccionar()`: devuelve {nombre_zip: ruta_fuente} ordenado.
      - `escribir(zip_salida, nombre, contenido)`: escribe una entrada con
        fecha y permisos fijos.
      - `empaquetar()`: crea el ZIP y su manifest.json de forma atomica.
      - `ejecutar()`: empaqueta y devuelve un resumen con contadores.

    Clase anidada:
      - `CacheComprobaciones`: subrutina `obtener()` que cachea licencia()
        y release() para no repetir regex y comprobaciones por archivo.
    """

    class CacheComprobaciones:
        """Guarda resultados de funciones para no repetirlos."""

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

        def invalidar(self) -> None:
            """Vacia la cache."""
            self._valores.clear()

    def __init__(
        self,
        python_base: Path | str | None = None,
        cerebro_base: Path | str | None = None,
        salida: Path | str | None = None,
        version: str | None = None,
        abi: str | None = None,
        usar_cache: bool = True,
    ) -> None:
        self.PYTHON_BASE = Path(python_base) if python_base is not None else PYTHON_BASE
        self.CEREBRO_BASE = Path(cerebro_base) if cerebro_base is not None else CEREBRO_BASE
        self.SALIDA = Path(salida) if salida is not None else SALIDA
        self.VERSION = VERSION if version is None else version
        self.ABI = ABI if abi is None else abi
        self.usar_cache = usar_cache
        self.cache = self.CacheComprobaciones()

    # -------------------------------------------------------------- comprobaciones
    def _con_cache(self, clave: Any, funcion: Callable[[], Any]) -> Any:
        if self.usar_cache:
            return self.cache.obtener(clave, funcion)
        return funcion()

    def licencia(self, ruta: Path) -> bool:
        """True si alguna parte de la ruta es de licencia/copyright."""
        return bool(self._con_cache(
            ("licencia", ruta),
            lambda: any(
                parte.lower().startswith(("license", "licence", "copying", "copyright", "notice"))
                for parte in ruta.parts
            ),
        ))

    def release(self, ruta: Path) -> bool:
        """True si el archivo es valido para publicar en el ZIP de release."""
        def _calcular() -> bool:
            nombre = ruta.name.lower()
            modulo = nombre.split(".", 1)[0]
            if modulo.endswith("_d") or ruta.suffix.lower() in {".pdb", ".pyc", ".pyo"}:
                return False
            etiqueta = re.search(r"\.(cp[^.]+)\.", nombre)
            if etiqueta and etiqueta.group(1) != self.ABI:
                return False
            if ruta.suffix.lower() in {".pyd", ".dll", ".exe"}:
                if modulo.startswith(("_test", "test_")) or modulo.endswith(("_test", "_tests")):
                    return False
            return not (nombre.startswith("test_") or nombre == "conftest.py")

        return bool(self._con_cache(("release", ruta), _calcular))

    def comprobar_ruta(self, ruta: Path, base: Path) -> None:
        """No seguir symlinks/junctions ni empaquetar contenido fuera de la fuente."""
        relativa = ruta.relative_to(base)
        actual = base
        for parte in ("", *relativa.parts):
            actual = actual / parte if parte else actual
            if actual.is_symlink() or actual.is_junction():
                raise ValueError(f"Enlace no permitido: {actual}")
        if not ruta.resolve().is_relative_to(base.resolve()):
            raise ValueError(f"Ruta fuera de la fuente: {ruta}")

    def recorrer(self, directorio: Path, base: Path) -> Iterator[Path]:
        """Recorre `directorio` en orden estable y devuelve archivos release."""
        self.comprobar_ruta(directorio, base)
        if not directorio.is_dir():
            raise FileNotFoundError(f"Falta directorio requerido: {directorio}")
        for ruta in sorted(directorio.iterdir(), key=lambda p: p.name.casefold()):
            if ruta.name.lower() in OMITIR_DIRECTORIOS:
                continue
            self.comprobar_ruta(ruta, base)
            if ruta.is_dir():
                yield from self.recorrer(ruta, base)
            elif ruta.is_file() and self.release(ruta):
                yield ruta

    # -------------------------------------------------------------- seleccion
    def seleccionar(self) -> dict[str, Path]:
        """Devuelve {nombre_entrada_zip: ruta_fuente} ordenado por nombre."""
        archivos: dict[str, Path] = {}
        nombres: set[str] = set()
        base_python = self.PYTHON_BASE
        base_cerebro = self.CEREBRO_BASE

        def agregar(ruta: Path, base: Path, prefijo: str) -> None:
            self.comprobar_ruta(ruta, base)
            if not ruta.is_file():
                raise FileNotFoundError(f"Falta archivo requerido: {ruta}")
            nombre = prefijo + "/" + ruta.relative_to(base).as_posix()
            if nombre.casefold() in nombres:
                raise ValueError(f"Entrada ZIP duplicada: {nombre}")
            nombres.add(nombre.casefold())
            archivos[nombre] = ruta

        for nombre in PYTHON_RAIZ:
            agregar(base_python / nombre, base_python, "python")
        runtimes = sorted(p for p in base_python.glob("vcruntime*.dll") if self.release(p))
        if not runtimes:
            raise FileNotFoundError("No hay vcruntime*.dll release en el Python base")
        for ruta in runtimes:
            agregar(ruta, base_python, "python")

        for ruta in self.recorrer(base_python / "DLLs", base_python):
            if ruta.suffix.lower() not in {".dll", ".pyd"}:
                continue
            if ruta.name.lower().startswith(("_tkinter", "tcl", "tk", "libtommath")):
                continue
            agregar(ruta, base_python, "python")

        lib = base_python / "Lib"
        for ruta in self.recorrer(lib, base_python):
            relativa = ruta.relative_to(lib)
            if ruta.name.lower() in {"sitecustomize.py", "usercustomize.py"}:
                continue
            if (ruta.suffix.lower() in EXTENSIONES_STDLIB
                    or relativa.as_posix() in VENV_RECURSOS or self.licencia(relativa)):
                agregar(ruta, base_python, "python")

        site = lib / "site-packages"
        for nombre in SITE_DIRECTORIOS:
            seleccionados = 0
            for ruta in self.recorrer(site / nombre, base_python):
                relativa = ruta.relative_to(site)
                # comtypes/gen contiene wrappers generados en esta maquina. Mantener
                # solo el inicializador para regenerarlos en el equipo de destino.
                if relativa.parts[:2] == ("comtypes", "gen") and relativa.as_posix() != "comtypes/gen/__init__.py":
                    continue
                if (ruta.suffix.lower() in EXTENSIONES_RUNTIME or ruta.name == "py.typed"
                        or relativa.as_posix() in RECURSOS_SITE or self.licencia(relativa)):
                    agregar(ruta, base_python, "python")
                    seleccionados += 1
            if not seleccionados:
                raise ValueError(f"Paquete permitido sin archivos de runtime: {nombre}")
        for nombre in SITE_MODULOS:
            agregar(site / nombre, base_python, "python")
        for patron in SITE_BINARIOS:
            coincidencias = sorted(p for p in site.glob(patron) if self.release(p))
            if not coincidencias:
                raise FileNotFoundError(f"Falta extensión release {self.ABI}: {patron}")
            for ruta in coincidencias:
                agregar(ruta, base_python, "python")

        # Nombre de distribucion normalizado, no un prefijo abierto (numpy != numpy_extra).
        for nombre in DISTRIBUCIONES:
            coincidencias = [
                p for p in site.glob("*.dist-info")
                if re.sub(r"[-_.]+", "_", p.name.split("-", 1)[0].lower()) == nombre
            ]
            if len(coincidencias) != 1:
                raise ValueError(f"Se esperaba un único dist-info de {nombre}: {coincidencias}")
            for ruta in self.recorrer(coincidencias[0], base_python):
                # direct_url puede revelar rutas locales o credenciales de instalacion.
                if ruta.name.lower() != "direct_url.json":
                    agregar(ruta, base_python, "python")

        for nombre in CEREBRO_ARCHIVOS:
            agregar(base_cerebro / nombre, base_cerebro, "celebro_3D")
        # Fallar antes de escribir si faltan piezas basicas para arrancar el runtime.
        for nombre in REQUERIDOS_RUNTIME:
            if nombre not in archivos:
                raise FileNotFoundError(f"Runtime incompleto: {nombre}")
        return dict(sorted(archivos.items()))

    # -------------------------------------------------------------- escritura
    @staticmethod
    def escribir(zip_salida: zipfile.ZipFile, nombre: str, contenido: bytes) -> None:
        """Escribe una entrada con orden, fecha y permisos fijos."""
        entrada = zipfile.ZipInfo(nombre, date_time=(1980, 1, 1, 0, 0, 0))
        entrada.create_system = 3
        entrada.external_attr = 0o100644 << 16
        zip_salida.writestr(
            entrada, contenido, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9,
        )

    def empaquetar(self, archivos: dict[str, Path] | None = None) -> dict[str, Any]:
        """Crea el ZIP con manifest.json de forma atomica y lo verifica."""
        if archivos is None:
            archivos = self.seleccionar()
        manifiesto: dict[str, Any] = {
            "schema_version": 1,
            "version": self.VERSION,
            "python_abi": self.ABI,
            "hash_algorithm": "SHA256",
            "files": [],
        }
        temporal: Path | None = None
        try:
            self.SALIDA.parent.mkdir(parents=True, exist_ok=True)
            # Publicacion atomica: un fallo no sustituye el ZIP anterior.
            with tempfile.NamedTemporaryFile(
                dir=self.SALIDA.parent, prefix="lucia_runtime_", suffix=".tmp", delete=False,
            ) as fichero:
                temporal = Path(fichero.name)
            with zipfile.ZipFile(temporal, "w", allowZip64=True) as paquete:
                for nombre, fuente in archivos.items():
                    contenido = fuente.read_bytes()
                    self.escribir(paquete, nombre, contenido)
                    manifiesto["files"].append({
                        "path": nombre,
                        "size": len(contenido),
                        "sha256": hashlib.sha256(contenido).hexdigest(),
                    })
                self.escribir(paquete, "manifest.json", (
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
            os.replace(temporal, self.SALIDA)
            temporal = None
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)

        total = sum(entrada["size"] for entrada in manifiesto["files"])
        return {
            "salida": str(self.SALIDA),
            "version": self.VERSION,
            "abi": self.ABI,
            "archivos": len(archivos),
            "sin_comprimir": total,
            "tamano_zip": self.SALIDA.stat().st_size,
            "manifiesto": manifiesto,
        }

    def ejecutar(self) -> dict[str, Any]:
        """Empaqueta el runtime y devuelve el resumen."""
        return self.empaquetar()


# ================================================================== funciones de modulo
def licencia(ruta: Path) -> bool:
    """True si alguna parte de la ruta es de licencia/copyright."""
    return EmpaquetadorRuntimeLucIA().licencia(ruta)


def release(ruta: Path) -> bool:
    """True si el archivo es valido para publicar en el ZIP de release."""
    return EmpaquetadorRuntimeLucIA().release(ruta)


def comprobar_ruta(ruta: Path, base: Path) -> None:
    """No seguir symlinks/junctions ni empaquetar contenido fuera de la fuente."""
    EmpaquetadorRuntimeLucIA().comprobar_ruta(ruta, base)


def recorrer(directorio: Path, base: Path) -> Iterator[Path]:
    """Recorre `directorio` en orden estable y devuelve archivos release."""
    yield from EmpaquetadorRuntimeLucIA().recorrer(directorio, base)


def seleccionar() -> dict[str, Path]:
    """Devuelve {nombre_entrada_zip: ruta_fuente} ordenado."""
    return EmpaquetadorRuntimeLucIA().seleccionar()


def escribir(zip_salida: zipfile.ZipFile, nombre: str, contenido: bytes) -> None:
    """Escribe una entrada del ZIP con fecha y permisos fijos."""
    EmpaquetadorRuntimeLucIA.escribir(zip_salida, nombre, contenido)


def main() -> dict[str, Any]:
    """Punto de entrada: empaqueta el runtime y muestra el resumen."""
    empaquetador = EmpaquetadorRuntimeLucIA()
    resultado = empaquetador.ejecutar()
    nombres = [entrada["path"] for entrada in resultado["manifiesto"]["files"]]
    print(f"Creado: {resultado['salida']}")
    print(
        f"v{resultado['version']} / {resultado['abi']}: "
        f"{resultado['archivos']} archivos + manifest.json"
    )
    print(
        f"Sin comprimir: {resultado['sin_comprimir'] / 1024**2:.2f} MiB; "
        f"ZIP: {resultado['tamano_zip'] / 1024**2:.2f} MiB"
    )
    print("Site-packages: " + ", ".join(sorted({
        nombre.split("/")[3] for nombre in nombres
        if nombre.startswith("python/Lib/site-packages/")
    })))
    print(
        f"Cerebro canónico: {len(CEREBRO_ARCHIVOS)} archivos .py; "
        "sin modelos ni datos de usuario"
    )
    return resultado


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    main()