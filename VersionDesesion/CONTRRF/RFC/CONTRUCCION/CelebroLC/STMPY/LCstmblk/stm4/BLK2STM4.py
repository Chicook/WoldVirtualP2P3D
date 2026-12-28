"""BLK2STM4 - Subsistemas stm2 (avisos, filtros y archivos) sin duplicacion.

Modulo autonomo para BKLC.py. Agrupa en una sola clase base las funciones
repetidas de los tres subsistemas (``cargar``, ``gestor``, ``panel`` e
``info``) y conserva la API publica de cada uno:

- ``Avisos``: emite avisos con ``stm2.BLK1STM2`` (``GestorAvisos``).
- ``Filtros``: valida filtros con ``stm2.BLK2STM2`` (``GestorFiltros``).
- ``Archivos``: usa ``stm2.BLK3STM2`` (``GestorIO``). Alias: EntradaSalida,
  IO y ES.

Los modulos stm2 se importan solo al usarse y se guardan en una cache de
clase. No importa nada de ``BKLC.py`` ni ejecuta acciones al importarse.

Uso::

    from stm4.BLK2STM4 import Avisos, Filtros, Archivos

    Avisos.avisar("hola")
    Filtros.filtrar(accion="ignore", mensaje="prueba")
    Archivos.panel()
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar

__all__ = [
    "SubsistemaSTM2",
    "Avisos",
    "Filtros",
    "Archivos",
    "EntradaSalida",
    "IO",
    "ES",
]

RAIZ_STMPY: Path = Path(__file__).resolve().parent.parent


class SubsistemaSTM2:
    """Base comun de los subsistemas stm2.

    Fusiona la carga perezosa con cache, la creacion del gestor, el panel y
    el resumen de informacion. Cada subclase solo declara sus datos y sus
    funciones propias.
    """

    MODULO: ClassVar[str] = ""
    ARCHIVO: ClassVar[str] = ""
    RUTA: ClassVar[Path]
    CLASE_PRINCIPAL: ClassVar[str] = ""
    CLASES: ClassVar[tuple[str, ...]] = ()
    _modulos: ClassVar[dict[str, ModuleType]] = {}

    @classmethod
    def cargar(cls) -> ModuleType:
        """Importa el modulo stm2 de la subclase y lo devuelve."""
        modulo = cls._modulos.get(cls.MODULO)
        if modulo is None:
            raiz = str(RAIZ_STMPY)
            if raiz not in sys.path:
                sys.path.insert(0, raiz)
            modulo = importlib.import_module(cls.MODULO)
            cls._modulos[cls.MODULO] = modulo
        return modulo

    @classmethod
    def gestor(cls) -> Any:
        """Devuelve una instancia nueva de la clase principal del modulo."""
        return getattr(cls.cargar(), cls.CLASE_PRINCIPAL)()

    @classmethod
    def panel(cls) -> str:
        """Devuelve el panel de informacion del modulo stm2."""
        return str(cls.cargar()._panel_info()["panel"])

    @classmethod
    def info(cls) -> dict[str, Any]:
        """Resumen del modulo: ruta, clases y hash del bloque."""
        modulo = cls.cargar()
        cadena = modulo.cadena_de_informacion()
        bloque = cadena.ultimo()
        return {
            "modulo": cls.ARCHIVO,
            "ruta": str(cls.RUTA),
            "clase_principal": cls.CLASE_PRINCIPAL,
            "clases": list(cls.CLASES),
            "bloque_hash": bloque.hash,
            "valida": cadena.es_valida(),
        }


class Avisos(SubsistemaSTM2):
    """Subsistema de avisos: usa ``stm2.BLK1STM2`` (``GestorAvisos``)."""

    MODULO: ClassVar[str] = "stm2.BLK1STM2"
    ARCHIVO: ClassVar[str] = "stm2/BLK1STM2.py"
    RUTA: ClassVar[Path] = RAIZ_STMPY / ARCHIVO
    CLASE_PRINCIPAL: ClassVar[str] = "GestorAvisos"
    CLASES: ClassVar[tuple[str, ...]] = ("GestorAvisos", "Aviso", "Contexto")

    @classmethod
    def avisar(cls, mensaje: str, accion: str = "default") -> dict[str, Any]:
        """Emite un aviso y devuelve el resultado.

        Si ``accion`` no es ``"default"``, aplica ``simplefilter(accion)``
        (y, por tanto, ``simplefilter`` con ``UserWarning``) antes.
        Devuelve ``{emitido, aviso, ficheros_ctrmd}`` o
        ``{emitido: False, error, ficheros_ctrmd}``.
        """
        gestor = cls.gestor()
        if accion and accion != "default":
            gestor.simplefilter(accion, UserWarning)
        try:
            aviso = gestor.avisar(mensaje, UserWarning)
        except UserWarning as error:
            return {"emitido": False, "error": str(error), "ficheros_ctrmd": []}
        return {
            "emitido": aviso is not None,
            "aviso": aviso.como_diccionario() if aviso is not None else None,
            "ficheros_ctrmd": list(gestor._contexto.ficheros),
        }


class Filtros(SubsistemaSTM2):
    """Subsistema de filtros: usa ``stm2.BLK2STM2`` (``GestorFiltros``)."""

    MODULO: ClassVar[str] = "stm2.BLK2STM2"
    ARCHIVO: ClassVar[str] = "stm2/BLK2STM2.py"
    RUTA: ClassVar[Path] = RAIZ_STMPY / ARCHIVO
    CLASE_PRINCIPAL: ClassVar[str] = "GestorFiltros"
    CLASES: ClassVar[tuple[str, ...]] = ("GestorFiltros", "Aviso")

    @classmethod
    def filtrar(
        cls,
        accion: str = "default",
        mensaje: str = "",
        categoria: str = "UserWarning",
        modulo: str = "",
        linea: int = 0,
        append: bool = False,
    ) -> dict[str, Any]:
        """Valida y anade un filtro con el modulo importado.

        Devuelve el resumen de ``filterwarnings`` (con la ruta de ctrmd) o
        ``{"error": "..."}`` si los datos del filtro no son validos.
        """
        modulo_filtros = cls.cargar()
        gestor = cls.gestor()
        try:
            return dict(
                gestor.filterwarnings(
                    accion,
                    mensaje,
                    modulo_filtros._resolver_categoria(categoria),
                    modulo,
                    linea,
                    append,
                )
            )
        except (ValueError, TypeError) as error:
            return {"error": str(error)}


class Archivos(SubsistemaSTM2):
    """Subsistema de entrada/salida: usa ``stm2.BLK3STM2`` (``GestorIO``)."""

    MODULO: ClassVar[str] = "stm2.BLK3STM2"
    ARCHIVO: ClassVar[str] = "stm2/BLK3STM2.py"
    RUTA: ClassVar[Path] = RAIZ_STMPY / ARCHIVO
    CLASE_PRINCIPAL: ClassVar[str] = "GestorIO"
    CLASES: ClassVar[tuple[str, ...]] = ("GestorIO", "GestorArchivos")


# Alias de nombres posibles para el subsistema de E/S.
EntradaSalida = Archivos
IO = Archivos
ES = Archivos
