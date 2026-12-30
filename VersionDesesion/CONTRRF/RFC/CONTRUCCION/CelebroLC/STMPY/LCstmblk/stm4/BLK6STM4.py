"""BLK6STM4 - Inventario ArChivosLC autonomo y optimizado.

Objetivo del modulo:
  - Exponer ``ArChivosLC`` como clase independiente para el inventario de
    archivos fuente de una sesion, reutilizando el escaner de BLK3STM4.
  - Fusionar en ``ArChivosLC.Subrutina`` las rutas de sesion, la generacion
    del JSON, la verificacion y el resumen, sin repetir el escaneo.
  - Mantener la misma API publica que la clase de BKLC, con menos codigo.

Estructura:
  - ``ArChivosLC``: clase principal; hereda la implementacion eficiente de
    ``stm4/BLK3STM4.py`` y anade la subrutina y ``crear``.
  - ``ArChivosLC.Subrutina``: resuelve la sesion, genera el inventario una
    sola vez, verifica el JSON y devuelve el resumen unificado.

El modulo no se importa desde BKLC hasta que se decida enlazarlo. Se puede
importar sin ejecutar nada y no crea carpetas hasta llamar a ``crear``,
``generar_json`` o ``registrar_bloque``.
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any, ClassVar

__all__ = ["ArChivosLC"]

STMPY_DIR: Path = Path(__file__).resolve().parent.parent


def _cargar_base() -> Any:
    """Carga stm4/BLK3STM4.py una sola vez, por nombre o por ruta exacta."""
    clave = "stm4.BLK3STM4"
    if clave in sys.modules:
        return sys.modules[clave]
    import importlib.util as _ilu

    ruta = Path(__file__).resolve().parent / "BLK3STM4.py"
    especificacion = _ilu.spec_from_file_location(clave, ruta)
    if especificacion is None or especificacion.loader is None:
        raise ImportError(f"No se pudo cargar el modulo {ruta}")
    modulo = _ilu.module_from_spec(especificacion)
    sys.modules[clave] = modulo
    especificacion.loader.exec_module(modulo)
    return modulo


_BASE = _cargar_base()


class ArChivosLC(_BASE.ArChivosLC):
    """Inventario de archivos fuente con una subrutina de trabajo unificada."""

    class Subrutina:
        """Fusiona rutas, generacion, verificacion y resumen del inventario.

        El escaneo se hace una sola vez y el JSON se lee de nuevo solo para
        construir el resumen. No repite el recorrido de archivos ni vuelve a
        calcular hashes.
        """

        def __init__(
            self,
            raiz: str | Path | None = None,
            sesion_uuid: str | None = None,
            calcular_sha256: bool = True,
        ) -> None:
            proyecto = ArChivosLC._raiz_proyecto()
            self.raiz: Path = (Path(raiz).resolve() if raiz is not None
                               else proyecto)
            self.sesion_uuid: str = (
                str(sesion_uuid) if sesion_uuid is not None
                else str(uuid.uuid4())
            )
            self.calcular_sha256: bool = bool(calcular_sha256)
            self._json: Path | None = None
            self._datos: dict[str, Any] | None = None

        # ------------------------------------------------------------ rutas
        def carpeta(self, crear: bool = False) -> Path:
            """Devuelve la carpeta de sesion; solo la crea si se pide."""
            sesion = ArChivosLC.EnTreNamientoLC(
                ArChivosLC._raiz_proyecto(), self.sesion_uuid
            )
            return sesion.crear() if crear else sesion.resolver()

        # ------------------------------------------------------- inventario
        def generar_json(self, recargar: bool = False) -> Path:
            """Genera el JSON una vez y lo reutiliza en las demas llamadas."""
            ruta = self._json
            if ruta is not None and ruta.is_file() and not recargar:
                return ruta
            ruta = ArChivosLC.generar_json(
                self.raiz,
                self.sesion_uuid,
                calcular_sha256=self.calcular_sha256,
            )
            self._json = ruta
            self._datos = None
            return ruta

        def datos(self, recargar: bool = False) -> dict[str, Any]:
            """Lee el JSON generado y lo mantiene en cache."""
            datos = self._datos
            if datos is not None and not recargar:
                return datos
            ruta = self.generar_json(recargar)
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            self._datos = datos
            return datos

        def verificar(self) -> bool:
            """Verifica la estructura del JSON generado."""
            return ArChivosLC.verificar_json(self.generar_json())

        def resumen(self) -> dict[str, Any]:
            """Devuelve la ruta, el total y los lenguajes del inventario."""
            ruta = self.generar_json()
            datos = self.datos()
            return {
                "ok": True,
                "json": str(ruta),
                "carpeta": str(self.carpeta()),
                "uuid": datos.get("uuid", self.sesion_uuid),
                "total_archivos": len(datos.get("archivos", [])),
                "resumen_lenguajes": dict(
                    datos.get("resumen_lenguajes", {})
                ),
            }

        def ejecutar(self, registrar: bool = False) -> dict[str, Any]:
            """Genera, verifica y resume el inventario en una sola llamada."""
            ruta = self.generar_json()
            valido = ArChivosLC.verificar_json(ruta)
            resultado = self.resumen()
            resultado["verificado"] = bool(valido)
            if registrar:
                resultado["registro"] = ArChivosLC.registrar_bloque(
                    self.sesion_uuid
                )
            return resultado

    # ------------------------------------------------------------- API publica
    @classmethod
    def crear(
        cls,
        raiz: str | Path | None = None,
        sesion_uuid: str | None = None,
        calcular_sha256: bool = True,
        registrar: bool = False,
    ) -> dict[str, Any]:
        """Crea el inventario con la subrutina y devuelve su resumen."""
        return cls.Subrutina(
            raiz, sesion_uuid, calcular_sha256
        ).ejecutar(registrar=registrar)
