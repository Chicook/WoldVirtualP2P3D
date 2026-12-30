"""BLK7STM4 - Contexto neuronal autonomo y optimizado.

Objetivo del modulo:
  - Convertir el estado del sistema en el vector de entrada de la neurona
    principal: cadena, validez, modulos stm1 y bloques de stm2.
  - Fusionar en ``Contexto.Subrutina`` la carga perezosa de BKLC, la
    lectura de la cadena, la conversion de hashes y los valores de stm2.
  - Evitar recorridos y conversiones repetidas: cada valor de hash se
    calcula una sola vez y los modulos stm2 se cargan bajo demanda.

Estructura:
  - ``Contexto``: clase principal con ``construir()``, que devuelve el
    vector y los nombres de sus entradas.
  - ``Contexto.Subrutina``: nucleo comun que resuelve BKLC, la cadena y
    los valores de los modulos.

El modulo no importa BKLC al cargarse. BKLC se carga solo cuando se llama a
``construir``. No se importa en ningun otro archivo; queda preparado para
enlazarse cuando se decida.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any, ClassVar

__all__ = ["Contexto", "MODULOS_INICIALES", "MODULOS_STM2"]

STMPY_DIR: Path = Path(__file__).resolve().parent.parent
MODULOS_INICIALES: tuple[str, ...] = tuple(
    f"BLK{i}STM1" for i in range(1, 11)
)
MODULOS_STM2: tuple[str, ...] = ("BLK1STM2", "BLK2STM2", "BLK3STM2")
CARGADORES_STM2: dict[str, str] = {
    "BLK1STM2": "Avisos",
    "BLK2STM2": "Filtros",
    "BLK3STM2": "Archivos",
}


class Contexto:
    """Convierte el estado de la cadena en el vector de entrada neuronal.

    El vector tiene tres valores de estado, diez valores de los modulos
    ``BLK1STM1..BLK10STM1`` y tres valores de ``BLK1STM2..BLK3STM2``.
    """

    DIMENSION: ClassVar[int] = 3 + len(MODULOS_INICIALES) + len(MODULOS_STM2)

    class Subrutina:
        """Subrutina unica de carga, hashes y construccion del vector."""

        def __init__(
            self,
            modulos: tuple[str, ...] | list[str] | None = None,
            modulos_stm2: tuple[str, ...] | list[str] | None = None,
            bklc: Any = None,
        ) -> None:
            self.modulos = tuple(modulos or MODULOS_INICIALES)
            self.modulos_stm2 = tuple(modulos_stm2 or MODULOS_STM2)
            self._bklc = bklc

        # ------------------------------------------------------------ BKLC
        def bklc(self) -> Any:
            """Devuelve BKLC; lo importa solo la primera vez que se usa."""
            if self._bklc is None:
                raiz = str(STMPY_DIR)
                if raiz not in sys.path:
                    sys.path.insert(0, raiz)
                self._bklc = importlib.import_module("BKLC")
            return self._bklc

        # ----------------------------------------------------------- hashes
        @staticmethod
        def valor_hash(bloque: Any) -> float:
            """Convierte los cuatro primeros hex del hash en un valor 0..1."""
            hash_bloque = getattr(bloque, "hash", "") if bloque is not None else ""
            if not hash_bloque:
                return 0.0
            try:
                return int(str(hash_bloque)[:4], 16) / 65535.0
            except (TypeError, ValueError):
                return 0.0

        # ------------------------------------------------------------ stm2
        def cargador_stm2(self, nombre: str) -> Any:
            """Devuelve el cargador de un modulo stm2 desde NeuronaPrincipal."""
            atributo = CARGADORES_STM2.get(nombre)
            if atributo is None:
                return None
            neurona = getattr(self.bklc(), "NeuronaPrincipal", None)
            return getattr(neurona, atributo, None) if neurona is not None else None

        def valor_stm2(self, nombre: str) -> float:
            """Valor del bloque de informacion de un modulo stm2."""
            cargador = self.cargador_stm2(nombre)
            if cargador is None:
                return 0.0
            try:
                modulo = cargador.cargar()
                bloque = modulo.cadena_de_informacion().ultimo()
                return self.valor_hash(bloque)
            except Exception:
                return 0.0

        # -------------------------------------------------------- construccion
        def construir(self) -> tuple[list[float], list[str]]:
            """Construye el vector y los nombres en un solo recorrido."""
            bk = self.bklc().BlockchainSTM()
            resumen = bk.resumen()
            total = len(self.modulos) + len(self.modulos_stm2) + 1
            divisor = max(total, 1)

            vector: list[float] = [
                float(resumen.get("bloques", 0)) / divisor,
                1.0 if resumen.get("valida") else 0.0,
                float(len(resumen.get("modulos", []))) / divisor,
            ]
            nombres: list[str] = ["bloques", "valida", "modulos"]

            for nombre in self.modulos:
                vector.append(self.valor_hash(bk.bloque_de_modulo(nombre)))
                nombres.append(nombre)

            for nombre in self.modulos_stm2:
                vector.append(self.valor_stm2(nombre))
                nombres.append(nombre)

            return vector, nombres

    # ------------------------------------------------------------- API publica
    def __init__(
        self,
        modulos: tuple[str, ...] | list[str] | None = None,
        modulos_stm2: tuple[str, ...] | list[str] | None = None,
        bklc: Any = None,
    ) -> None:
        self.modulos = list(modulos or MODULOS_INICIALES)
        self.modulos_stm2 = list(modulos_stm2 or MODULOS_STM2)
        self._subrutina = self.Subrutina(
            self.modulos, self.modulos_stm2, bklc
        )

    def construir(self) -> tuple[list[float], list[str]]:
        """Devuelve (vector de entradas, nombre de cada entrada)."""
        return self._subrutina.construir()
