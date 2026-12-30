"""BLK8STM4 - Refuerzo de importaciones de modulos LC, autonomo.

Objetivo del modulo:
  - Cargar modulos del proyecto con reintento y respaldo por ruta exacta
    cuando la importacion normal falla.
  - Evitar imports repetidos: los modulos y los errores quedan en cache.
  - Centralizar la carga de los grupos stm1, stm2, stm3 y stm4 en una
    unica clase reutilizable, sin cargar BKLC al importar este modulo.

Estructura:
  - ``RefuerzoImportaciones``: clase principal con ``cargar``,
    ``cargar_grupo``, ``cargar_stm4``, ``cargar_todos`` y ``errores``.
  - ``RefuerzoImportaciones.Subrutina``: fusiona resolucion de rutas,
    importacion normal, respaldo por archivo, cache y registro de errores.

El modulo no se importa en ningun otro archivo. Se puede importar sin
ejecutar nada y no carga modulos del proyecto hasta llamar a sus metodos.
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from typing import Any, ClassVar

__all__ = ["RefuerzoImportaciones"]

STMPY_DIR: Path = Path(__file__).resolve().parent.parent


class RefuerzoImportaciones:
    """Carga modulos LC con importacion normal y respaldo por ruta exacta."""

    NOMBRE: ClassVar[str] = "RefuerzoImportaciones"
    GRUPOS: ClassVar[tuple[str, ...]] = ("stm1", "stm2", "stm3", "stm4")
    _subrutina: ClassVar["RefuerzoImportaciones.Subrutina | None"] = None

    class Subrutina:
        """Subrutina comun de rutas, carga, respaldo, cache y errores."""

        def __init__(self, raiz: str | Path | None = None) -> None:
            self.raiz: Path = (Path(raiz).resolve() if raiz is not None
                               else STMPY_DIR)
            self._cache: dict[str, Any] = {}
            self._errores: dict[str, str] = {}

        # ------------------------------------------------------------ rutas
        def ruta_grupo(self, grupo: str) -> Path:
            """Devuelve la carpeta de un grupo (stm1, stm2, stm3 o stm4)."""
            return self.raiz / str(grupo)

        def ruta_modulo(self, grupo: str, nombre: str) -> Path:
            """Devuelve la ruta del archivo de un modulo dentro de su grupo."""
            return self.ruta_grupo(grupo) / f"{nombre}.py"

        # --------------------------------------------------------- importar
        def _importar_normal(self, nombre: str) -> Any:
            """Intenta la importacion normal por sys.path."""
            raiz = str(self.raiz)
            if raiz not in sys.path:
                sys.path.insert(0, raiz)
            return importlib.import_module(nombre)

        def importar_por_ruta(self, nombre: str, ruta: str | Path) -> Any:
            """Carga un archivo exacto con importlib y lo registra en sys.modules."""
            archivo = Path(ruta)
            if not archivo.is_file():
                raise FileNotFoundError(f"No existe el modulo {archivo}")
            especificacion = importlib.util.spec_from_file_location(
                nombre, archivo
            )
            if especificacion is None or especificacion.loader is None:
                raise ImportError(f"No se pudo cargar el modulo {archivo}")
            modulo = importlib.util.module_from_spec(especificacion)
            sys.modules[nombre] = modulo
            especificacion.loader.exec_module(modulo)
            return modulo

        def importar(
            self,
            nombre: str,
            ruta: str | Path | None = None,
            recargar: bool = False,
        ) -> Any:
            """Importa un modulo y, si falla, prueba su archivo exacto.

            Guarda el resultado o el error para no repetir el mismo intento.
            Con ``recargar=True`` fuerza una carga nueva.
            """
            if not recargar and nombre in self._cache:
                return self._cache[nombre]
            if not recargar and nombre in self._errores:
                raise ImportError(self._errores[nombre])
            self._errores.pop(nombre, None)
            try:
                modulo = self._importar_normal(nombre)
            except Exception as error_normal:
                if ruta is None:
                    self._errores[nombre] = (
                        f"{type(error_normal).__name__}: {error_normal}"
                    )
                    raise
                try:
                    modulo = self.importar_por_ruta(nombre, ruta)
                except Exception as error_ruta:
                    self._errores[nombre] = (
                        f"{type(error_normal).__name__}: {error_normal}; "
                        f"respaldo: {type(error_ruta).__name__}: {error_ruta}"
                    )
                    raise ImportError(self._errores[nombre]) from error_ruta
            self._cache[nombre] = modulo
            return modulo

        def cargar_grupo(
            self,
            grupo: str,
            patron: str = "BLK*.py",
            recargar: bool = False,
        ) -> dict[str, Any]:
            """Carga todos los modulos BLK de un grupo en orden alfabetico."""
            carpeta = self.ruta_grupo(grupo)
            cargados: dict[str, Any] = {}
            if not carpeta.is_dir():
                self._errores[grupo] = f"No existe la carpeta {carpeta}"
                return cargados
            propio = Path(__file__).stem if carpeta.resolve() == STMPY_DIR / "stm4" else ""
            for archivo in sorted(carpeta.glob(patron)):
                if not archivo.is_file() or archivo.stem == propio:
                    continue
                nombre = f"{grupo}.{archivo.stem}"
                try:
                    cargados[nombre] = self.importar(
                        nombre, archivo, recargar=recargar
                    )
                except Exception:
                    continue
            return cargados

        def cargar_stm4(self, recargar: bool = False) -> dict[str, Any]:
            """Carga los modulos stm4 disponibles sin cargar BKLC."""
            return self.cargar_grupo("stm4", recargar=recargar)

        def cargar_todos(self, recargar: bool = False) -> dict[str, Any]:
            """Carga todos los grupos stm1, stm2, stm3 y stm4."""
            cargados: dict[str, Any] = {}
            for grupo in RefuerzoImportaciones.GRUPOS:
                cargados.update(self.cargar_grupo(grupo, recargar=recargar))
            return cargados

        # ------------------------------------------------------------ estado
        def errores(self) -> dict[str, str]:
            """Devuelve una copia de los errores de importacion registrados."""
            return dict(self._errores)

        def disponibles(self) -> tuple[str, ...]:
            """Devuelve los nombres de los modulos cargados correctamente."""
            return tuple(sorted(self._cache))

        def limpiar_cache(self) -> None:
            """Vacia la cache de modulos y errores."""
            self._cache.clear()
            self._errores.clear()

    # ------------------------------------------------------------- API publica
    @classmethod
    def subrutina(
        cls,
        raiz: str | Path | None = None,
    ) -> "RefuerzoImportaciones.Subrutina":
        """Devuelve la subrutina compartida; la crea en la primera llamada."""
        if cls._subrutina is None or raiz is not None:
            cls._subrutina = cls.Subrutina(raiz)
        return cls._subrutina

    @classmethod
    def cargar(
        cls,
        nombre: str,
        ruta: str | Path | None = None,
        recargar: bool = False,
    ) -> Any:
        """Carga un modulo por nombre, con respaldo opcional por ruta."""
        return cls.subrutina().importar(nombre, ruta, recargar)

    @classmethod
    def cargar_grupo(
        cls,
        grupo: str,
        patron: str = "BLK*.py",
        recargar: bool = False,
    ) -> dict[str, Any]:
        """Carga los modulos de un grupo completo."""
        return cls.subrutina().cargar_grupo(grupo, patron, recargar)

    @classmethod
    def cargar_stm4(cls, recargar: bool = False) -> dict[str, Any]:
        """Carga los modulos stm4 disponibles."""
        return cls.subrutina().cargar_stm4(recargar)

    @classmethod
    def cargar_todos(cls, recargar: bool = False) -> dict[str, Any]:
        """Carga los modulos de stm1, stm2, stm3 y stm4."""
        return cls.subrutina().cargar_todos(recargar)

    @classmethod
    def errores(cls) -> dict[str, str]:
        """Devuelve los errores de importacion registrados."""
        return cls.subrutina().errores()

    @classmethod
    def disponibles(cls) -> tuple[str, ...]:
        """Devuelve los modulos cargados correctamente."""
        return cls.subrutina().disponibles()

    @classmethod
    def limpiar_cache(cls) -> None:
        """Vacia la cache de modulos y errores."""
        cls.subrutina().limpiar_cache()
