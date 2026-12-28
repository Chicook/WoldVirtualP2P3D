"""
BLK9STM1 - Soporte de compilacion para macOS (estilo _osx_support).

Objetivo original: copia de `_osx_support.py` de CPython. Ayuda a compilar
extensiones en macOS: busca ejecutables y herramientas de compilacion
(clang, xcrun), lee la version de macOS, ajusta las variables de
configuracion (`CFLAGS`, `LDFLAGS`, `CPPFLAGS`, `CXXFLAGS`) para quitar
arquitecturas o SDK no disponibles, corrige los argumentos del compilador y
calcula la cadena de plataforma (`macosx-...`).

Adaptacion al sistema:
  - Clase principal `SoporteOSX`: unica puerta de entrada. Delegada en dos
    clases anidadas (subsistemas) que reparten el trabajo.
  - Clases anidadas dentro de `SoporteOSX`:
      * `Sonda`: habla con el sistema (busca ejecutables, lee la salida de
        comandos, detecta la version de macOS y el SDK por defecto).
        Todo se guarda en cache: no se repite una busqueda ni una lectura.
      * `Ajustador`: toca solo diccionarios de configuracion (no habla con
        el sistema salvo a traves de la `Sonda`). Unifica los bucles que
        antes se repetian en 4 funciones con `_aplicar_a_vars` y usa
        decoradores para cachear y para no romper si algo falla.
  - Decoradores:
      * `cacheado`: guarda el resultado de un metodo en `self._cache`.
      * `resiliente`: si una llamada al sistema falla, lo anota y devuelve
        un valor por defecto en vez de lanzar la excepcion.
  - Constantes que el fragmento original usaba sin definir (`_INITPRE`,
    `_UNIVERSAL_CONFIG_VARS`, `_COMPILER_CONFIG_VARS`) quedan definidas en
    el modulo, explicadas en comentario.
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import contextlib  # cierra el fichero temporal con seguridad
import functools  # conserva el nombre de los metodos decorados
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import logging  # registro de avisos
import os  # rutas, entorno y system()
import re  # limpieza de banderas -arch y -isysroot
import sys  # salida de pantalla y sistema actual
import tempfile  # fichero temporal para capturar la salida de un comando
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
from typing import Any, Callable  # tipos genericos

# ------------------------------------------------------------------ cache pyc
# Los .pyc del proyecto no se guardan en __pycache__ junto al codigo: se
# guardan en ConsTructorBKPRCN/CHPY mientras el programa se ejecuta y se
# borran al terminar (la carpeta queda vacia). Se consigue con
# sys.pycache_prefix, que le dice a Python donde escribir los .pyc.
import atexit as _atexit, shutil as _shutil, sys as _sys
from pathlib import Path as _Path

_BASE = _Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name == "stm1" else _BASE
_CHPY = _RAIZ / "ConsTructorBKPRCN" / "CHPY"
if not getattr(_sys, "_chpy_registrado", False):
    _sys.pycache_prefix = str(_CHPY)
    _CHPY.mkdir(parents=True, exist_ok=True)

    def _limpiar_chpy() -> None:
        """Borra el contenido de CHPY y los __pycache__ del proyecto."""
        for _hijo in list(_CHPY.iterdir()):
            if _hijo.is_dir():
                _shutil.rmtree(_hijo, ignore_errors=True)
            else:
                _hijo.unlink(missing_ok=True)
        for _sobrante in (_RAIZ / "__pycache__", _RAIZ / "stm1" / "__pycache__"):
            _shutil.rmtree(_sobrante, ignore_errors=True)

    _atexit.register(_limpiar_chpy)
    _sys._chpy_registrado = True

logger = logging.getLogger("BLK9STM1")

# ------------------------------------------------------------------ constantes
# El fragmento original las usaba sin incluirlas. Se definen aqui con los
# valores que usa CPython:
#   _INITPRE: prefijo de la clave donde se guarda el valor original de una
#             variable antes de modificarla (para poder restaurarla).
#   _UNIVERSAL_CONFIG_VARS: variables con banderas -arch / -isysroot.
#   _COMPILER_CONFIG_VARS: variables que llevan la ruta del compilador.
_INITPRE = "_OSX_SUPPORT_INITIAL_"
_UNIVERSAL_CONFIG_VARS = ("CFLAGS", "LDFLAGS", "CPPFLAGS")
_COMPILER_CONFIG_VARS = ("CFLAGS", "CXXFLAGS", "CPPFLAGS", "LDFLAGS")

RUTA_PLIST_VERSION = "/System/Library/CoreServices/SystemVersion.plist"


# ------------------------------------------------------------------ decoradores
def cacheado(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: guarda el resultado de `func` en `self._cache`.

    La clave es (nombre de la funcion, argumentos, kwargs ordenados). La
    segunda llamada con los mismos datos devuelve lo guardado sin repetir
    el sondeo (por ejemplo, no vuelve a buscar un ejecutable en el PATH).
    """

    @functools.wraps(func)
    def envoltura(self: Any, *args: Any, **kwargs: Any) -> Any:
        clave = (func.__name__, args, tuple(sorted(kwargs.items())))
        if clave not in self._cache:
            self._cache[clave] = func(self, *args, **kwargs)
        return self._cache[clave]

    return envoltura


def resiliente(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorador: si `func` lanza una excepcion, devuelve None y lo anota.

    Sirve para funciones que hablan con el sistema (leer ficheros, ejecutar
    comandos): un fallo no detiene el programa; queda en `logger.debug`.
    """

    @functools.wraps(func)
    def envoltura(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except Exception as err:
            logger.debug("%s fallo: %s", func.__name__, err)
            return None

    return envoltura


# ================================================================== clase principal
class SoporteOSX:
    """Soporte de compilacion y plataforma para macOS.

    La clase principal solo coordina. El trabajo real esta en sus dos
    subsistemas anidados:
      - `self.sonda` (`Sonda`): ejecutables, comandos, version y SDK.
      - `self.ajustador` (`Ajustador`): variables de configuracion y
        argumentos del compilador.

    Metodos publicos:
      - `find_executable`, `find_build_tool`: busqueda de herramientas.
      - `get_system_version`, `get_system_version_tuple`: version de macOS.
      - `default_sysroot`, `supports_universal_builds`, `supports_arm64_builds`.
      - `find_appropriate_compiler`, `compiler_fixup`.
      - `customize_config_vars`, `customize_compiler`, `get_platform_osx`.
      - `resumen`, `info`.
    """

    # -------------------------------------------------------------- subsistema 1
    class Sonda:
        """Subsistema de sondeo del sistema (con cache por instancia).

        Busca ejecutables en el PATH o con xcrun, lee la salida de comandos
        sin usar `subprocess` (para no romper el arranque de Python) y
        detecta la version de macOS leyendo `SystemVersion.plist`.
        """

        def __init__(self) -> None:
            # Cache de resultados de los metodos decorados con `@cacheado`.
            self._cache: dict[Any, Any] = {}
            # Cache interna de versiones (separada por claridad).
            self._version: str | None = None
            self._version_tuple: tuple[int, ...] | None = None

        @cacheado
        def find_executable(self, executable: str, path: str | None = None) -> str | None:
            """Busca `executable` en las carpetas de `path` (por defecto PATH).

            Devuelve la ruta completa del fichero, o None si no aparece.
            En Windows añade `.exe` si falta, igual que el original.
            """
            if path is None:
                path = os.environ.get("PATH", "")
            paths = path.split(os.pathsep)
            _, ext = os.path.splitext(executable)
            if sys.platform == "win32" and ext != ".exe":
                executable = executable + ".exe"
            if not os.path.isfile(executable):
                for carpeta in paths:
                    candidato = os.path.join(carpeta, executable)
                    if os.path.isfile(candidato):
                        return candidato
                return None
            return executable

        @cacheado
        @resiliente
        def read_output(self, commandstring: str, capture_stderr: bool = False) -> str | None:
            """Ejecuta `commandstring` y devuelve su salida recortada o None.

            Usa un fichero temporal porque `os.popen` no vale durante el
            arranque de Python. Si el comando falla (codigo distinto de 0),
            devuelve None. El decorador `resiliente` evita que un fallo del
            sistema rompa la llamada.
            """
            try:
                fp = tempfile.NamedTemporaryFile(delete=False)
            except Exception:
                fp = open("/tmp/_osx_support.%s" % (os.getpid(),), "w+b")
            with contextlib.closing(fp):
                if capture_stderr:
                    cmd = "%s >'%s' 2>&1" % (commandstring, fp.name)
                else:
                    cmd = "%s 2>/dev/null >'%s'" % (commandstring, fp.name)
                codigo = os.system(cmd)
                if codigo:
                    return None
                try:
                    with open(fp.name, "rb") as lectura:
                        return lectura.read().decode("utf-8", errors="replace").strip()
                finally:
                    try:
                        os.unlink(fp.name)
                    except OSError:
                        pass

        def find_build_tool(self, toolname: str) -> str:
            """Busca una herramienta de compilacion; si no, pregunta a xcrun.

            Devuelve la ruta o '' si no se encuentra (como el original).
            """
            return (
                self.find_executable(toolname)
                or self.read_output("/usr/bin/xcrun -find %s" % (toolname,))
                or ""
            )

        @cacheado
        def get_system_version(self) -> str:
            """Devuelve la version de macOS como texto ('14.5'), o ''.

            Lee `ProductUserVisibleVersion` del plist de SystemVersion.
            Se evita `platform.mac_ver` para no fallar durante el arranque.
            """
            if self._version is None:
                self._version = ""
                try:
                    with open(RUTA_PLIST_VERSION, encoding="utf-8") as f:
                        contenido = f.read()
                except OSError:
                    pass  # darwin sin plist: se queda vacio
                else:
                    m = re.search(
                        r"<key>ProductUserVisibleVersion</key>\s*"
                        r"<string>(.*?)</string>",
                        contenido,
                    )
                    if m is not None:
                        self._version = ".".join(m.group(1).split(".")[:2])
            return self._version

        def get_system_version_tuple(self) -> tuple[int, ...]:
            """Devuelve la version de macOS como tupla comparable, o ()."""
            if self._version_tuple is None:
                texto = self.get_system_version()
                if texto:
                    try:
                        self._version_tuple = tuple(int(i) for i in texto.split("."))
                    except ValueError:
                        self._version_tuple = ()
                else:
                    self._version_tuple = ()
            return self._version_tuple

        @cacheado
        def supports_universal_builds(self) -> bool:
            """True si se supone soporte de compilaciones universales (>=10.4)."""
            version = self.get_system_version_tuple()
            return bool(version >= (10, 4)) if version else False

        @cacheado
        def supports_arm64_builds(self) -> bool:
            """True si se soportan compilaciones arm64 (macOS 11 o mas)."""
            version = self.get_system_version_tuple()
            return version >= (11, 0) if version else False

        @cacheado
        def default_sysroot(self, cc: str) -> str:
            """Devuelve la raiz del SDK por defecto para el compilador `cc`.

            Mira las carpetas de include que imprime el compilador con
            `-v`. Si no encuentra nada, devuelve '/'.
            """
            contenido = self.read_output("%s -c -E -v - </dev/null" % (cc,), True)
            en_include = False
            sysroot: str | None = None
            for linea in (contenido or "").splitlines():
                if linea.startswith("#include <...>"):
                    en_include = True
                elif linea.startswith("End of search list"):
                    en_include = False
                elif en_include:
                    linea = linea.strip()
                    if linea == "/usr/include":
                        sysroot = "/"
                    elif linea.endswith(".sdk/usr/include"):
                        sysroot = linea[:-12]
            return sysroot if sysroot is not None else "/"

    # -------------------------------------------------------------- subsistema 2
    class Ajustador:
        """Subsistema de ajustes sobre las variables de configuracion.

        Trabaja sobre un diccionario `config_vars` (como el de `sysconfig`)
        y usa la `Sonda` para lo que necesita del sistema. Las cuatro
        funciones que antes repetian el mismo bucle por `_UNIVERSAL_CONFIG_VARS`
        (`remove_universal_flags`, `remove_unsupported_archs`,
        `override_all_archs`, `check_for_unavailable_sdk`) ahora usan la
        subrutina unica `_aplicar_a_vars`.
        """

        def __init__(self, sonda: Any) -> None:
            self.sonda = sonda
            self.initpre = _INITPRE
            # Cache de resultados de metodos decorados con `@cacheado`.
            self._cache: dict[Any, Any] = {}

        # ---------------------------------------------------- variables
        def save_modified_value(self, config_vars: dict[str, str], cv: str, nuevo: str) -> None:
            """Guarda `nuevo` en `config_vars[cv]` y el valor original una vez."""
            viejo = config_vars.get(cv, "")
            if (viejo != nuevo) and (self.initpre + cv not in config_vars):
                config_vars[self.initpre + cv] = viejo
            config_vars[cv] = nuevo

        def remove_original_values(self, config_vars: dict[str, str]) -> None:
            """Quita las copias de valores originales (claves con `_INITPRE`)."""
            for clave in list(config_vars):
                if clave.startswith(self.initpre):
                    del config_vars[clave]

        def _aplicar_a_vars(
            self,
            config_vars: dict[str, str],
            transformacion: Callable[[str], str],
            variables: tuple[str, ...] = _UNIVERSAL_CONFIG_VARS,
        ) -> dict[str, str]:
            """Subrutina unica: aplica `transformacion` a cada variable.

            Recorre `variables` (por defecto CFLAGS, LDFLAGS y CPPFLAGS). Si
            la variable existe en `config_vars` y no esta fijada en el
            entorno (`os.environ`), guarda el valor original y el nuevo.
            Es el bucle que el original repetia en cuatro funciones.
            """
            for cv in variables:
                if cv in config_vars and cv not in os.environ:
                    self.save_modified_value(config_vars, cv, transformacion(config_vars[cv]))
            return config_vars

        # ---------------------------------------------------- limpieza de banderas
        def remove_universal_flags(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Quita `-arch X` y `-isysroot ruta` de todas las variables."""

            def limpiar(flags: str) -> str:
                flags = re.sub(r"-arch\s+\w+\s", " ", flags, flags=re.ASCII)
                flags = re.sub(r"-isysroot\s*\S+", " ", flags)
                return flags

            return self._aplicar_a_vars(config_vars, limpiar)

        def remove_unsupported_archs(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Quita `-arch ppc*` si el compilador no compila para PPC."""
            # Si el usuario fijo CC en el entorno, no se toca nada.
            if "CC" in os.environ:
                return config_vars
            if re.search(r"-arch\s+ppc", config_vars.get("CFLAGS", "")) is not None:
                # Prueba rapida de compilacion para ppc (sin subprocess).
                cc = config_vars.get("CC", "cc").replace("'", "'\"'\"'")
                orden = (
                    "echo 'int main{};' | "
                    "'%s' -c -arch ppc -x c -o /dev/null /dev/null 2>/dev/null" % (cc,)
                )
                if os.system(orden):
                    # Fallo: se supone que no hay soporte PPC y se quitan
                    # las banderas ppc de cada variable.
                    return self._aplicar_a_vars(
                        config_vars, lambda flags: re.sub(r"-arch\s+ppc\w*\s", " ", flags)
                    )
            return config_vars

        def override_all_archs(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Permite cambiar las arquitecturas con la variable ARCHFLAGS."""
            if "ARCHFLAGS" in os.environ:
                arch = os.environ["ARCHFLAGS"]

                def cambiar(flags: str) -> str:
                    if "-arch" not in flags:
                        return flags
                    flags = re.sub(r"-arch\s+\w+\s", " ", flags)
                    return flags + " " + arch

                return self._aplicar_a_vars(config_vars, cambiar)
            return config_vars

        def check_for_unavailable_sdk(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Quita `-isysroot ruta` si esa ruta de SDK no existe en disco."""
            cflags = config_vars.get("CFLAGS", "")
            m = re.search(r"-isysroot\s*(\S+)", cflags)
            if m is not None and not os.path.exists(m.group(1)):
                return self._aplicar_a_vars(
                    config_vars,
                    lambda flags: re.sub(r"-isysroot\s*\S+(?:\s|$)", " ", flags),
                )
            return config_vars

        # ---------------------------------------------------- compilador
        def find_appropriate_compiler(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Busca un compilador valido (clang) y actualiza las variables.

            Si el usuario fijo CC en el entorno, no cambia nada. Si el
            compilador no esta en el PATH o es GCC antiguo, intenta clang
            (en el PATH o con xcrun). Si no encuentra ninguno, lanza
            SystemError, igual que el original.
            """
            if "CC" in os.environ:
                return config_vars
            cc = oldcc = config_vars["CC"].split()[0]
            if not self.sonda.find_executable(cc):
                cc = self.sonda.find_build_tool("clang")
            elif os.path.basename(cc).startswith("gcc"):
                # Comprueba si es LLVM-GCC (mal compilador para Python).
                data = self.sonda.read_output(
                    "'%s' --version" % (cc.replace("'", "'\"'\"'"),)
                )
                if data and "llvm-gcc" in data:
                    cc = self.sonda.find_build_tool("clang")
            if not cc:
                raise SystemError("Cannot locate working compiler")
            if cc != oldcc:
                # Sustituye el compilador conservando los argumentos extra.
                for cv in _COMPILER_CONFIG_VARS:
                    if cv in config_vars and cv not in os.environ:
                        partes = config_vars[cv].split()
                        if partes:
                            partes[0] = cc if cv != "CXX" else cc + "++"
                            self.save_modified_value(config_vars, cv, " ".join(partes))
            return config_vars

        def compiler_fixup(self, compiler_so: list[str], cc_args: list[str]) -> list[str]:
            """Quita `-isysroot` y `-arch` si el usuario ya los pone en cc_args.

            Es necesario porque `-arch` solo añade arquitecturas (no se
            pueden quitar) y GCC falla si hay dos `-isysroot`. Si el usuario
            puso ARCHFLAGS en el entorno, se usan esas arquitecturas.
            """
            strip_arch = strip_sysroot = False
            compiler_so = list(compiler_so)

            if not self.sonda.supports_universal_builds():
                # macOS anterior a 10.4: no hay -arch ni -isysroot.
                strip_arch = strip_sysroot = True
            else:
                strip_arch = "-arch" in cc_args
                strip_sysroot = any(arg.startswith("-isysroot") for arg in cc_args)

            if strip_arch or "ARCHFLAGS" in os.environ:
                while True:
                    try:
                        indice = compiler_so.index("-arch")
                        del compiler_so[indice:indice + 2]
                    except ValueError:
                        break
            elif not self.sonda.supports_arm64_builds():
                # Quita "-arch arm64" si no se soporta arm64.
                for indice in reversed(range(len(compiler_so))):
                    if (indice + 1 < len(compiler_so)
                            and compiler_so[indice] == "-arch"
                            and compiler_so[indice + 1] == "arm64"):
                        del compiler_so[indice:indice + 2]

            if "ARCHFLAGS" in os.environ and not strip_arch:
                # El usuario puso sus propias arquitecturas en el entorno.
                compiler_so = compiler_so + os.environ["ARCHFLAGS"].split()

            if strip_sysroot:
                while True:
                    indices = [i for i, x in enumerate(compiler_so) if x.startswith("-isysroot")]
                    if not indices:
                        break
                    indice = indices[0]
                    if compiler_so[indice] == "-isysroot":
                        # "-isysroot" y la ruta van en dos argumentos.
                        del compiler_so[indice:indice + 2]
                    else:
                        # "-isysroot/ruta" va en un solo argumento.
                        del compiler_so[indice:indice + 1]

            # Avisa si el SDK usado en la compilacion no existe en disco.
            sysroot = self._buscar_sysroot(cc_args) or self._buscar_sysroot(compiler_so)
            if sysroot and not os.path.isdir(sysroot):
                sys.stderr.write(
                    f"Compiling with an SDK that doesn't seem to exist: {sysroot}\n"
                )
                sys.stderr.write("Please check your Xcode installation\n")
                sys.stderr.flush()
            return compiler_so

        @staticmethod
        def _buscar_sysroot(argumentos: list[str]) -> str | None:
            """Devuelve la ruta del primer `-isysroot` de la lista, o None."""
            for indice, valor in enumerate(argumentos):
                if valor.startswith("-isysroot"):
                    if valor == "-isysroot":
                        return argumentos[indice + 1] if indice + 1 < len(argumentos) else None
                    return valor[len("-isysroot"):]
            return None

        # ---------------------------------------------------- configuracion
        def customize_config_vars(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Ajusta las variables de configuracion segun el entorno.

            Quita banderas universales si el sistema no las soporta, aplica
            ARCHFLAGS y elimina SDK que no existan. No busca compilador
            todavia (eso se hace al pedir la primera compilacion).
            """
            if not self.sonda.supports_universal_builds():
                self.remove_universal_flags(config_vars)
            self.override_all_archs(config_vars)
            self.check_for_unavailable_sdk(config_vars)
            return config_vars

        def customize_compiler(self, config_vars: dict[str, str]) -> dict[str, str]:
            """Busca compilador, quita PPC si no se soporta y aplica ARCHFLAGS."""
            self.find_appropriate_compiler(config_vars)
            self.remove_unsupported_archs(config_vars)
            self.override_all_archs(config_vars)
            return config_vars

        def get_platform_osx(
            self,
            config_vars: dict[str, str],
            osname: str,
            release: str,
            machine: str,
        ) -> tuple[str, str, str]:
            """Filtra la plataforma para la cadena `macosx-...`.

            Usa `MACOSX_DEPLOYMENT_TARGET` si esta, si no la version del
            sistema. Si hay banderas `-arch`, calcula el tipo de maquina
            (`universal2`, `intel`, `fat`, `universal`, ...). Lanza
            ValueError si la combinacion de arquitecturas no se conoce.
            """
            macver = config_vars.get("MACOSX_DEPLOYMENT_TARGET", "")
            if macver and "." not in macver:
                # Version de una sola cifra como "14" -> "14.0".
                macver += ".0"
            macrelease = self.sonda.get_system_version() or macver
            macver = macver or macrelease

            if macver:
                release = macver
                osname = "macosx"

                # Se usa el CFLAGS original para no cambiar el tipo de maquina.
                cflags = config_vars.get(self.initpre + "CFLAGS", config_vars.get("CFLAGS", ""))
                if macrelease:
                    try:
                        macrelease = tuple(int(i) for i in macrelease.split(".")[0:2])
                    except ValueError:
                        macrelease = (10, 3)
                else:
                    macrelease = (10, 3)

                if (macrelease >= (10, 4)) and "-arch" in cflags.strip():
                    # Compilacion universal (binarios "fat").
                    machine = "fat"
                    archs = tuple(sorted(set(re.findall(r"-arch\s+(\S+)", cflags))))
                    tabla = {
                        ("i386", "ppc"): "fat",
                        ("i386", "x86_64"): "intel",
                        ("i386", "ppc", "x86_64"): "fat3",
                        ("ppc64", "x86_64"): "fat64",
                        ("i386", "ppc", "ppc64", "x86_64"): "universal",
                        ("arm64", "x86_64"): "universal2",
                    }
                    if len(archs) == 1:
                        machine = archs[0]
                    elif archs in tabla:
                        machine = tabla[archs]
                    else:
                        raise ValueError("Don't know machine value for archs=%r" % (archs,))
                elif machine == "i386":
                    # uname devuelve i386 aunque el Python sea de 64 bits.
                    if sys.maxsize >= 2 ** 32:
                        machine = "x86_64"
                elif machine in ("PowerPC", "Power_Macintosh"):
                    # Nombre limpio para la arquitectura PowerPC.
                    machine = "ppc64" if sys.maxsize >= 2 ** 32 else "ppc"

            return (osname, release, machine)

        def resumen(self, config_vars: dict[str, str] | None = None) -> dict[str, Any]:
            """Devuelve un resumen de version, soporte y plataforma filtrada."""
            ajustes = {} if config_vars is None else config_vars
            maquina = os.uname().machine if hasattr(os, "uname") else "unknown"
            plataforma = self.get_platform_osx(ajustes, sys.platform, "", maquina)
            return {
                "version_sistema": self.sonda.get_system_version(),
                "version_tupla": list(self.sonda.get_system_version_tuple()),
                "universal": self.sonda.supports_universal_builds(),
                "arm64": self.sonda.supports_arm64_builds(),
                "plataforma": list(plataforma),
                "variables": ajustes,
            }

    # -------------------------------------------------------------- construccion
    def __init__(self, sonda: "SoporteOSX.Sonda | None" = None) -> None:
        # Crea los dos subsistemas anidados; el ajustador usa la misma sonda.
        self.sonda = sonda if sonda is not None else self.Sonda()
        self.ajustador = self.Ajustador(self.sonda)
        self._cache: dict[Any, Any] = {}

    # -------------------------------------------------------------- atajos publicos
    def find_executable(self, executable: str, path: str | None = None) -> str | None:
        """Atajo: busca un ejecutable en el PATH (o en `path`)."""
        return self.sonda.find_executable(executable, path)

    def find_build_tool(self, toolname: str) -> str:
        """Atajo: busca una herramienta de compilacion (PATH o xcrun)."""
        return self.sonda.find_build_tool(toolname)

    def get_system_version(self) -> str:
        """Atajo: version de macOS como texto, o ''."""
        return self.sonda.get_system_version()

    def get_system_version_tuple(self) -> tuple[int, ...]:
        """Atajo: version de macOS como tupla, o ()."""
        return self.sonda.get_system_version_tuple()

    def default_sysroot(self, cc: str) -> str:
        """Atajo: raiz del SDK por defecto para `cc`."""
        return self.sonda.default_sysroot(cc)

    def supports_universal_builds(self) -> bool:
        """Atajo: True si se soportan compilaciones universales."""
        return self.sonda.supports_universal_builds()

    def supports_arm64_builds(self) -> bool:
        """Atajo: True si se soportan compilaciones arm64."""
        return self.sonda.supports_arm64_builds()

    def compiler_fixup(self, compiler_so: list[str], cc_args: list[str]) -> list[str]:
        """Atajo: corrige los argumentos del compilador."""
        return self.ajustador.compiler_fixup(compiler_so, cc_args)

    def customize_config_vars(self, config_vars: dict[str, str]) -> dict[str, str]:
        """Atajo: ajusta las variables de configuracion."""
        return self.ajustador.customize_config_vars(config_vars)

    def customize_compiler(self, config_vars: dict[str, str]) -> dict[str, str]:
        """Atajo: ajusta el compilador en las variables de configuracion."""
        return self.ajustador.customize_compiler(config_vars)

    def get_platform_osx(
        self, config_vars: dict[str, str], osname: str, release: str, machine: str
    ) -> tuple[str, str, str]:
        """Atajo: filtra la plataforma para `macosx-...`."""
        return self.ajustador.get_platform_osx(config_vars, osname, release, machine)

    @cacheado
    def resumen(self, config_vars: dict[str, str] | None = None) -> dict[str, Any]:
        """Devuelve el resumen del sistema y de la plataforma filtrada."""
        return self.ajustador.resumen(config_vars)

    # -------------------------------------------------------------- informacion
    def info(self) -> dict[str, Any]:
        """Crea el bloque de informacion y devuelve el panel y la cadena."""
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        return {
            "panel": crear_panel(lineas),
            "cadena": [b.como_diccionario() for b in cadena.bloques],
            "valida": cadena.es_valida(),
        }


# ------------------------------------------------------------------ extensiones
# [NUEVO - COMENTADO POR EL MOMENTO]
# Los nombres antiguos de nivel de modulo (`_find_executable`,
# `customize_compiler`, `get_platform_osx`, etc.) ya no se crean. Si otro
# codigo los importa, se pueden recuperar con funciones cortas como esta:
#
# def customize_config_vars(_config_vars):
#     """Atajo antiguo: ajusta las variables de configuracion."""
#     return SoporteOSX().customize_config_vars(_config_vars)


# ================================================================== blockchain
# Minima arquitectura tipo blockchain local para este modulo.
#
# Que construye:
#   - `Bloque`: indice, marca de tiempo, datos, hash del bloque anterior y
#     su propio hash SHA-256.
#   - `CadenaBloques`: bloque genesis + bloques enlazados por hash, con
#     `es_valida()` para detectar alteraciones.
#   - `crear_panel()`: dibuja el panel de texto en la terminal.
#   - `cadena_de_informacion()`: cadena con el bloque que describe el modulo.

HASH_GENESIS = "0" * 64


class Bloque:
    """Un bloque de la cadena con su huella SHA-256."""

    def __init__(
        self,
        indice: int,
        datos: Any,
        hash_previo: str = HASH_GENESIS,
        marca_tiempo: str | None = None,
    ) -> None:
        self.indice = indice
        self.datos = datos
        self.hash_previo = hash_previo
        # Si no se pasa marca de tiempo se usa la hora actual en UTC.
        self.marca_tiempo = marca_tiempo or datetime.now(timezone.utc).isoformat()
        self.hash = self.calcular_hash()

    def calcular_hash(self) -> str:
        """Devuelve el SHA-256 (hexadecimal) del contenido del bloque."""
        contenido = json.dumps(
            {
                "indice": self.indice,
                "marca_tiempo": self.marca_tiempo,
                "datos": self.datos,
                "hash_previo": self.hash_previo,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def como_diccionario(self) -> dict[str, Any]:
        """Devuelve el bloque como diccionario."""
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "datos": self.datos,
            "hash_previo": self.hash_previo,
            "hash": self.hash,
        }


class CadenaBloques:
    """Cadena de bloques enlazados por hash."""

    def __init__(self) -> None:
        self.bloques: list[Bloque] = [
            Bloque(0, {"tipo": "genesis", "modulo": "BLK9STM1"}, HASH_GENESIS)
        ]

    def ultimo(self) -> Bloque:
        """Devuelve el ultimo bloque de la cadena."""
        return self.bloques[-1]

    def agregar_bloque(self, datos: Any) -> Bloque:
        """Crea un bloque con `datos`, lo enlaza al anterior y lo añade."""
        anterior = self.ultimo()
        bloque = Bloque(len(self.bloques), datos, anterior.hash)
        self.bloques.append(bloque)
        return bloque

    def es_valida(self) -> bool:
        """Devuelve True si la cadena no fue alterada."""
        for posicion, bloque in enumerate(self.bloques):
            if bloque.calcular_hash() != bloque.hash:
                return False
            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:
                return False
        return True


TEXTO_INFO = [
    "BLK9STM1 - SOPORTE DE COMPILACION PARA MACOS",
    "",
    "QUE HACE:",
    "  Adaptacion de _osx_support de CPython. Ayuda a compilar en macOS:",
    "  busca ejecutables y herramientas (clang, xcrun), lee la version del",
    "  sistema, limpia banderas -arch y -isysroot de CFLAGS/LDFLAGS/CPPFLAGS,",
    "  corrige los argumentos del compilador y calcula la plataforma.",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK9STM1.py resumen",
    "              python stm1/BLK9STM1.py info",
    "  en codigo:  from stm1.BLK9STM1 import SoporteOSX",
    "              s = SoporteOSX()",
    "              s.get_system_version()          -> '14.5' o ''",
    "              s.supports_arm64_builds()       -> True/False",
    "              s.customize_config_vars(vars)   -> vars ajustadas",
    "              s.compiler_fixup(compiler_so, cc_args)",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques local.",
    "  Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_panel(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un panel de texto con bordes ASCII para la terminal."""
    interior = ancho - 4
    envueltas: list[str] = []
    for linea in lineas:
        if not linea:
            envueltas.append("")
        else:
            envueltas.extend(textwrap.wrap(linea, width=interior) or [""])
    borde = "+" + "-" * (ancho - 2) + "+"
    filas = [borde]
    for linea in envueltas:
        filas.append("| " + linea.ljust(interior) + " |")
    filas.append(borde)
    return "\n".join(filas)


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo."""
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK9STM1",
            "descripcion": "Soporte de compilacion macOS con clase SoporteOSX y clases anidadas Sonda y Ajustador.",
            "uso": "SoporteOSX().customize_config_vars(vars) | python stm1/BLK9STM1.py resumen|info",
        }
    )
    return cadena


# ------------------------------------------------------------------ linea de ordenes
def configurar_salida() -> None:
    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: resumen e info."""
    parser = argparse.ArgumentParser(
        prog="BLK9STM1",
        description="Soporte de compilacion para macOS (estilo _osx_support).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("resumen", help="muestra version, soporte universal/arm64 y plataforma")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="resumen")

    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        print(SoporteOSX().info()["panel"])
        return 0
    args = parser.parse_args(argumentos)
    soporte = SoporteOSX()
    if args.orden == "info":
        datos_info = soporte.info()
        print(json.dumps(datos_info, indent=2, ensure_ascii=False)
              if args.json else datos_info["panel"])
        return 0
    resumen = soporte.resumen()
    if args.json:
        print(json.dumps(resumen, indent=2, ensure_ascii=False))
    else:
        print(f"Version sistema : {resumen['version_sistema'] or '(no disponible)'}")
        print(f"Tupla version   : {resumen['version_tupla']}")
        print(f"Universal       : {'si' if resumen['universal'] else 'no'}")
        print(f"arm64           : {'si' if resumen['arm64'] else 'no'}")
        print(f"Plataforma      : {'-'.join(str(x) for x in resumen['plataforma'])}")
    return 0


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
