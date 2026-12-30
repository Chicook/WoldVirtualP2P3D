"""BLK2STM4 - Activador independiente del entorno virtual del proyecto.

Modulo autonomo basado en la clase ``ActivadorEntornoVenv`` de ``BLK1STM4``.
No importa nada de ``BKLC.py`` ni de ``stm1``/``stm2``/``stm3`` y no ejecuta
ninguna accion al importarse: todo el trabajo ocurre al llamar a ``activar()``.

Uso previsto (cuando se decida importarlo)::

    from stm4.BLK2STM4 import ActivadorEntornoVenv, activar_entorno

    activar_entorno()                 # usa la raiz detectada desde este archivo
    ActivadorEntornoVenv(r"E:\\CelebroLC").activar()

El modulo agrupa la logica en clases anidadas con una unica responsabilidad:

- ``Rutas``: resuelve la raiz, la carpeta del venv, el Python y site-packages.
- ``Entorno``: construye y aplica VIRTUAL_ENV, PATH y la marca de relanzado.
- ``Relanzador``: decide si se puede relanzar y ejecuta el mismo comando.
- ``ActivadorEntornoVenv``: fachada con la API publica del activador.
"""
from __future__ import annotations

import os
import site
import subprocess
import sys
from pathlib import Path
from typing import Final

__all__ = ["ActivadorEntornoVenv", "activar_entorno", "main"]


class ActivadorEntornoVenv:
    """Activa el entorno virtual ``lucIA`` del proyecto sin salir de Python.

    Mantiene la misma API publica que la clase original de ``BLK1STM4``
    (``existe_venv``, ``ya_relanzado``, ``python_actual_es_venv``,
    ``puede_relanzar``, ``construir_entorno``, ``construir_argumentos``,
    ``relanzar``, ``activar_en_proceso`` y ``activar``) pero delega cada tarea
    en una clase anidada pequena y reutilizable.
    """

    VARIABLE_ACTIVO: Final[str] = "STMPY_VENV_ACTIVO"
    MARCAS_SIN_RELANZAR: Final[tuple[str, ...]] = ("-c",)
    CARPETAS_VENV: Final[tuple[str, ...]] = ("lucIA", "venv", ".venv")

    # ------------------------------------------------------------ clases anidadas
    class Rutas:
        """Rutas calculadas del proyecto y de su entorno virtual."""

        __slots__ = ("raiz_proyecto", "carpeta_venv", "python_venv", "site_packages")

        def __init__(self, raiz_proyecto: str | Path | None = None) -> None:
            self.raiz_proyecto: Path = (
                Path(raiz_proyecto).expanduser().resolve()
                if raiz_proyecto is not None
                else self.raiz_por_defecto()
            )
            self.carpeta_venv: Path = self._resolver_carpeta_venv()
            self.python_venv: Path = self._resolver_python()
            self.site_packages: Path = self._resolver_site_packages()

        @staticmethod
        def raiz_por_defecto() -> Path:
            """Busca la raiz del proyecto desde la ubicacion de este archivo."""
            actual = Path(__file__).resolve().parent
            for base in (actual, *actual.parents):
                if (base / "STMPY" / "BKLC.py").is_file():
                    return base
                if (base / ".dev").is_dir() and (base / "python").is_dir():
                    return base
            return actual.parent

        def _candidatas_venv(self) -> tuple[Path, ...]:
            raiz = self.raiz_proyecto
            return (
                raiz.parent / "lucIA",
                *(raiz / nombre for nombre in ActivadorEntornoVenv.CARPETAS_VENV),
            )

        def _resolver_carpeta_venv(self) -> Path:
            candidatas = self._candidatas_venv()
            for carpeta in candidatas:
                if self._python_en(carpeta) is not None:
                    return carpeta
            return candidatas[0]

        @staticmethod
        def _python_en(carpeta_venv: Path) -> Path | None:
            for relativa in (("Scripts", "python.exe"), ("bin", "python")):
                candidato = carpeta_venv.joinpath(*relativa)
                if candidato.is_file():
                    return candidato
            return None

        def _resolver_python(self) -> Path:
            encontrado = self._python_en(self.carpeta_venv)
            if encontrado is not None:
                return encontrado
            return self.carpeta_venv / "Scripts" / "python.exe"

        def _resolver_site_packages(self) -> Path:
            candidatas = (
                self.carpeta_venv / "Lib" / "site-packages",
                *self.carpeta_venv.glob("lib/python*/site-packages"),
            )
            for candidata in candidatas:
                if candidata.is_dir():
                    return candidata
            return candidatas[0]

        @property
        def existe_python(self) -> bool:
            """True si el Python del venv existe en disco."""
            return self.python_venv.is_file()

        @property
        def existe_site_packages(self) -> bool:
            """True si la carpeta site-packages del venv existe."""
            return self.site_packages.is_dir()

    class Entorno:
        """Variables de entorno y site-packages del venv."""

        __slots__ = ("_rutas", "_variable")

        def __init__(self, rutas: "ActivadorEntornoVenv.Rutas", variable_activo: str) -> None:
            self._rutas = rutas
            self._variable = variable_activo

        def marcado(self) -> bool:
            """True si este proceso ya paso por un relanzado."""
            return os.environ.get(self._variable) == "1"

        def _path_con_venv(self, path_actual: str) -> str:
            bin_venv = str(self._rutas.python_venv.parent)
            return bin_venv + os.pathsep + path_actual

        def construir(self) -> dict[str, str]:
            """Devuelve el entorno para el proceso hijo con el venv activo."""
            entorno = dict(os.environ)
            entorno[self._variable] = "1"
            entorno["VIRTUAL_ENV"] = str(self._rutas.carpeta_venv)
            entorno["PATH"] = self._path_con_venv(entorno.get("PATH", ""))
            return entorno

        def aplicar_en_proceso(self) -> bool:
            """Activa el venv en el proceso actual sin relanzar."""
            if not self._rutas.existe_site_packages:
                return False
            ruta = str(self._rutas.site_packages)
            if ruta not in sys.path:
                sys.path.insert(0, ruta)
            site.addsitedir(ruta)  # procesa los ficheros .pth del venv
            os.environ["VIRTUAL_ENV"] = str(self._rutas.carpeta_venv)
            os.environ["PATH"] = self._path_con_venv(os.environ.get("PATH", ""))
            return True

    class Relanzador:
        """Reejecuta el comando actual con el Python del venv."""

        __slots__ = ("_rutas", "_entorno", "_marcas")

        def __init__(
            self,
            rutas: "ActivadorEntornoVenv.Rutas",
            entorno: "ActivadorEntornoVenv.Entorno",
            marcas: tuple[str, ...],
        ) -> None:
            self._rutas = rutas
            self._entorno = entorno
            self._marcas = marcas

        def puede(self) -> bool:
            """True si el comando actual se puede reconstruir y relanzar."""
            return bool(sys.argv) and sys.argv[0] not in self._marcas

        def construir_argumentos(self) -> list[str]:
            """Argumentos actuales con la ruta del script resuelta."""
            argumentos = list(sys.argv)
            if argumentos:
                script = Path(argumentos[0])
                if script.is_file():
                    argumentos[0] = str(script.resolve())
            return argumentos

        def comando(self) -> list[str]:
            """Comando completo: Python del venv + argumentos actuales."""
            return [str(self._rutas.python_venv), *self.construir_argumentos()]

        def ejecutar(self) -> int:
            """Ejecuta el comando con el entorno del venv y devuelve su codigo."""
            resultado = subprocess.run(self.comando(), env=self._entorno.construir())
            return int(resultado.returncode)

    # ------------------------------------------------------------------ ciclo de vida
    def __init__(self, raiz_proyecto: str | Path | None = None) -> None:
        self.rutas = self.Rutas(raiz_proyecto)
        self.entorno = self.Entorno(self.rutas, self.VARIABLE_ACTIVO)
        self.relanzador = self.Relanzador(
            self.rutas, self.entorno, self.MARCAS_SIN_RELANZAR
        )

    # ---------------------------------------------- propiedades compatibles
    @property
    def raiz_proyecto(self) -> Path:
        """Raiz del proyecto usada para localizar el venv."""
        return self.rutas.raiz_proyecto

    @property
    def carpeta_venv(self) -> Path:
        """Carpeta del entorno virtual (por ejemplo ``E:/CelebroLC/lucIA``)."""
        return self.rutas.carpeta_venv

    @property
    def python_venv(self) -> Path:
        """Ruta del ejecutable Python del entorno virtual."""
        return self.rutas.python_venv

    @property
    def site_packages(self) -> Path:
        """Carpeta site-packages del entorno virtual."""
        return self.rutas.site_packages

    # ---------------------------------------------- comprobaciones
    def existe_venv(self) -> bool:
        """Indica si el Python del entorno virtual esta en disco."""
        return self.rutas.existe_python

    def ya_relanzado(self) -> bool:
        """Indica si este proceso ya paso por un relanzado."""
        return self.entorno.marcado()

    def python_actual_es_venv(self) -> bool:
        """Indica si ``sys.executable`` es el Python del entorno virtual."""
        try:
            return Path(sys.executable).resolve() == self.python_venv.resolve()
        except OSError:
            return False

    def puede_relanzar(self) -> bool:
        """Indica si el comando actual se puede reconstruir y relanzar."""
        return self.relanzador.puede()

    # ---------------------------------------------- preparacion y relanzado
    def construir_entorno(self) -> dict[str, str]:
        """Devuelve el entorno del hijo con VIRTUAL_ENV y PATH del venv."""
        return self.entorno.construir()

    def construir_argumentos(self) -> list[str]:
        """Devuelve los argumentos actuales con la ruta del script resuelta."""
        return self.relanzador.construir_argumentos()

    def relanzar(self) -> None:
        """Repite el comando actual con el Python del venv y termina."""
        raise SystemExit(self.relanzador.ejecutar())

    def activar_en_proceso(self) -> bool:
        """Activa el venv en el proceso actual sin relanzar.

        Agrega ``lucIA/Lib/site-packages`` a ``sys.path`` y define
        ``VIRTUAL_ENV`` y ``PATH``. Devuelve True si pudo agregar el
        site-packages del venv.
        """
        return self.entorno.aplicar_en_proceso()

    def activar(self) -> bool:
        """Activa el entorno virtual del proyecto.

        No hace nada si el proceso ya usa el Python del venv o si el venv no
        existe. Si puede relanzar, repite el comando y termina. Si el
        relanzado falla, activa el venv en el proceso actual.

        Devuelve True si activo el venv en el proceso actual y False si no
        hizo cambios.
        """
        if self.ya_relanzado() or not self.existe_venv():
            return False
        if self.python_actual_es_venv():
            return False
        if self.puede_relanzar():
            try:
                self.relanzar()
            except OSError:
                pass
        return self.activar_en_proceso()


def activar_entorno(raiz_proyecto: str | Path | None = None) -> bool:
    """Atajo de modulo para activar el entorno virtual ``lucIA``."""
    return ActivadorEntornoVenv(raiz_proyecto).activar()


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada al ejecutar el archivo directamente."""
    del argv  # sin opciones por ahora: activa y cierra
    activar_entorno()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())