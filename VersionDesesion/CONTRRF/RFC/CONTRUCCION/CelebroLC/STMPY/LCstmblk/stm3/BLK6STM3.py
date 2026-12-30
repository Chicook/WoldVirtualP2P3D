"""
BLK6STM3 - Accesores SBSTM perezosos para RPLC, IAFREE, STYLOS, voz y registros.

Que hace:
  - Expone las puertas de LucIA a los subsistemas SBSTM: procesador RPLC,
    reprocesador de respuestas, cliente IAFREE, motor de estilos STYLOS,
    motor de voz y registros STM_JSON / STM_HRTS.
  - Importa cada subsistema solo la primera vez que se usa y guarda el
    resultado, incluido el fallo, para no repetir imports ni avisos.
  - Si un subsistema no esta disponible, devuelve None o el texto original,
    igual que el modulo original.

Estructura:
  - `AccesoresSBSTM`: clase principal con funciones concretas por subsistema,
    cache de resolucion, `limpiar_cache`, `disponibles` y `bloque_terminal`.
  - `GestorJSONLucIA` y `GestorHRTLucIA`: puertas a los registros centrales.
  - Funciones de modulo con los mismos nombres de la API original.

Se puede importar sin ejecutar nada. Uso: python stm3/BLK6STM3.py
"""

# Los subsistemas SBSTM, STM_JSON y STM_HRTS viven en TLLDCD/src y se resuelven en ejecucion.
# pyright: reportMissingImports=false

from __future__ import annotations

import importlib  # import perezoso de cada subsistema SBSTM
import logging  # avisos de subsistemas no disponibles
from typing import Any, Dict, Final, List, Optional

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.CMFG.SBSTM")

_PREFIJO_SBSTM = "SBSTM.SistemasLC"
_MOD_RPLC = f"{_PREFIJO_SBSTM}.STM_SBTM_2.RPLC"
_MOD_IAFREE = f"{_PREFIJO_SBSTM}.STM_SBTM_1.IAFREE"
_MOD_STYLOS = f"{_PREFIJO_SBSTM}.STM_SBTM_3.STYLOS"
_MOD_VOZ = f"{_PREFIJO_SBSTM}.STM_SBTM_3.voice_engine"
_MOD_JSON = "STM_JSON.STM_LC.registro_json"
_MOD_HRTS = "STM_HRTS.utils.add_utils.registro_hrts"

__all__: Final[List[str]] = [
    # RPLC
    "obtener_procesador_rplc",
    "reprocesar_respuesta_lucia",
    # IAFREE / STYLOS
    "obtener_servicio_iafree",
    "obtener_motor_stylos",
    # VOICE ENGINE
    "obtener_motor_voz",
    "reproducir_voz_lucia",
    "cancelar_voz_lucia",
    # REGISTROS
    "GestorJSONLucIA",
    "GestorHRTLucIA",
    # CLASE Y ENTRADA
    "AccesoresSBSTM",
    "main",
]


# ================================================================== clase principal
class AccesoresSBSTM:
    """Puertas perezosas a los subsistemas SBSTM con cache por instancia."""

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}
        self._gestor_json: Optional[GestorJSONLucIA] = None
        self._gestor_hrt: Optional[GestorHRTLucIA] = None
        self.aciertos: int = 0
        self.fallos: int = 0

    # -------------------------------------------------------------- cache
    def _resolver(
        self,
        clave: str,
        modulo: str,
        atributo: str,
        etiqueta: str,
        aviso: bool = True,
        llamar: bool = True,
    ) -> Any:
        """Importa un atributo una sola vez; guarda exito o fallo en cache."""
        if clave in self._cache:
            self.aciertos += 1
            return self._cache[clave]
        self.fallos += 1
        try:
            mod = importlib.import_module(modulo)
            valor = getattr(mod, atributo)
            if llamar:
                valor = valor()
        except Exception as _err:
            if aviso:
                logger.warning("[SBSTM] %s no disponible: %s", etiqueta, _err)
            valor = None
        self._cache[clave] = valor
        return valor

    def limpiar_cache(self) -> None:
        """Olvida los resultados guardados para reintentar los imports."""
        self._cache.clear()
        self._gestor_json = None
        self._gestor_hrt = None
        self.aciertos = 0
        self.fallos = 0

    def disponibles(self) -> dict[str, bool]:
        """Resuelve cada subsistema y devuelve si quedo disponible."""
        return {
            "rplc": self.obtener_procesador_rplc() is not None,
            "iafree": self.obtener_servicio_iafree() is not None,
            "stylos": self.obtener_motor_stylos() is not None,
            "voz": self.obtener_motor_voz() is not None,
            "json": self._resolver(
                "json_registro", _MOD_JSON, "get_registro", "STM_JSON"
            ) is not None,
            "hrts": self._resolver(
                "hrts_registro", _MOD_HRTS, "get_registro_hrts", "STM_HRTS"
            ) is not None,
        }

    # -------------------------------------------------------------- RPLC
    def obtener_procesador_rplc(self) -> Optional[Any]:
        """Instancia singleton de ProcesadorRPLC o None si no esta disponible."""
        return self._resolver(
            "rplc", _MOD_RPLC, "get_procesador_rplc", "RPLC"
        )

    def reprocesar_respuesta_lucia(
        self,
        texto_bruto: str,
        contexto_neuronal: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Pasa el texto crudo por RPLC; si falla, devuelve el texto original."""
        funcion = self._resolver(
            "rplc_reprocesar", _MOD_RPLC, "reprocesar_para_lucia", "RPLC",
            aviso=False, llamar=False,
        )
        if funcion is None:
            return texto_bruto
        try:
            return funcion(texto_bruto, contexto_neuronal)
        except Exception:
            return texto_bruto

    # -------------------------------------------------------------- IAFREE
    def obtener_servicio_iafree(self) -> Optional[Any]:
        """Cliente singleton de inferencia gratuita OpenRouter."""
        return self._resolver(
            "iafree", _MOD_IAFREE, "get_cliente_iafree", "IAFREE"
        )

    # -------------------------------------------------------------- STYLOS
    def obtener_motor_stylos(self) -> Optional[Any]:
        """Clase EstiloTerminalLucIA del motor de estilos visuales."""
        return self._resolver(
            "stylos", _MOD_STYLOS, "EstiloTerminalLucIA", "STYLOS"
        )

    # -------------------------------------------------------------- VOZ
    def obtener_motor_voz(self) -> Optional[Any]:
        """Instancia global del motor de voz de LucIA."""
        return self._resolver(
            "voz", _MOD_VOZ, "get_voice_engine", "Voice engine"
        )

    def _funcion_voz(self, clave: str, atributo: str) -> Optional[Any]:
        return self._resolver(
            clave, _MOD_VOZ, atributo, "Voice engine",
            aviso=False, llamar=False,
        )

    def reproducir_voz_lucia(
        self,
        texto: str,
        esperar: bool = False,
        emocion: Optional[float] = None,
    ) -> None:
        """Reproduce texto con la voz juvenil oficial de LucIA."""
        funcion = self._funcion_voz("voz_speak", "speak")
        if funcion is None:
            return
        try:
            funcion(texto, esperar=esperar, emocion=emocion)
        except Exception as _err:
            logger.debug("[SBSTM] Reproduccion de voz omitida: %s", _err)

    def cancelar_voz_lucia(self) -> None:
        """Interrumpe cualquier emision sonora de LucIA."""
        funcion = self._funcion_voz("voz_cancel", "cancel_speech")
        if funcion is None:
            return
        try:
            funcion()
        except Exception as _err:
            logger.debug("[SBSTM] Cancelacion de voz omitida: %s", _err)

    # -------------------------------------------------------------- registros
    def gestor_json(self) -> GestorJSONLucIA:
        """Devuelve la puerta cacheada al registro central STM_JSON."""
        if self._gestor_json is None:
            self._gestor_json = GestorJSONLucIA()
        return self._gestor_json

    def gestor_hrt(self) -> GestorHRTLucIA:
        """Devuelve la puerta cacheada al manifiesto STM_HRTS."""
        if self._gestor_hrt is None:
            self._gestor_hrt = GestorHRTLucIA()
        return self._gestor_hrt

    # -------------------------------------------------------------- terminal
    def bloque_terminal(self) -> None:
        """Bloque corto con lo que hace y el estado de los subsistemas."""
        estados = self.disponibles()
        activos = [k for k, ok in estados.items() if ok]
        lineas = (
            "BLK6STM3 · Accesores SBSTM de LucIA (RPLC, IAFREE, STYLOS, voz y registros)",
            "Que hace: importa cada subsistema solo al usarlo, cachea el resultado",
            "y devuelve None o el texto original si el subsistema no esta disponible.",
            "Disponibles: " + (", ".join(activos) if activos else "ninguno")
            + " | No disponibles: "
            + (", ".join(k for k, ok in estados.items() if not ok) or "ninguno"),
            f"Cache: {self.aciertos} aciertos / {self.fallos} imports nuevos",
        )
        borde = "=" * 72
        print(borde)
        for linea in lineas:
            print(linea)
        print(borde)


# ================================================================== registros
class GestorJSONLucIA:
    """Puerta del orquestador al registro central STM_JSON."""

    def __init__(self) -> None:
        try:
            from STM_JSON.STM_LC.registro_json import get_registro
            self.registro = get_registro()
        except Exception:
            self.registro = None

    def config_ia(self) -> Dict[str, Any]:
        try:
            return self.registro.config_ia_local() if self.registro else {}
        except Exception:
            return {}

    def linea_estado(self) -> str:
        if not self.registro:
            return "STM_JSON no disponible"
        try:
            res = self.registro.resumen()
            ok = sum(1 for r in res if r["existe"])
            return f"STM_JSON: {ok}/{len(res)} registrados"
        except Exception:
            return "STM_JSON error"


class GestorHRTLucIA:
    """Puerta del orquestador al manifiesto STM_HRTS/pyproject.toml."""

    def __init__(self) -> None:
        try:
            from STM_HRTS.utils.add_utils.registro_hrts import get_registro_hrts
            self.registro = get_registro_hrts()
        except Exception:
            self.registro = None

    def linea_estado(self) -> str:
        try:
            return self.registro.linea_estado() if self.registro else "STM_HRTS no disponible"
        except Exception:
            return "STM_HRTS error"


# ================================================================== API de modulo
_ACCESORES = AccesoresSBSTM()


def obtener_procesador_rplc() -> Optional[Any]:
    """Devuelve la instancia singleton de ProcesadorRPLC."""
    return _ACCESORES.obtener_procesador_rplc()


def reprocesar_respuesta_lucia(
    texto_bruto: str,
    contexto_neuronal: Optional[Dict[str, Any]] = None,
) -> str:
    """Pasa el texto crudo por RPLC y devuelve la voz propia de LucIA."""
    return _ACCESORES.reprocesar_respuesta_lucia(texto_bruto, contexto_neuronal)


def obtener_servicio_iafree() -> Optional[Any]:
    """Devuelve el cliente singleton de inferencia gratuita OpenRouter."""
    return _ACCESORES.obtener_servicio_iafree()


def obtener_motor_stylos() -> Optional[Any]:
    """Devuelve la clase EstiloTerminalLucIA del motor de estilos visuales."""
    return _ACCESORES.obtener_motor_stylos()


def obtener_motor_voz() -> Optional[Any]:
    """Retorna la instancia global del motor de voz de LucIA."""
    return _ACCESORES.obtener_motor_voz()


def reproducir_voz_lucia(
    texto: str,
    esperar: bool = False,
    emocion: Optional[float] = None,
) -> None:
    """Reproduce texto con la voz juvenil oficial de LucIA."""
    _ACCESORES.reproducir_voz_lucia(texto, esperar=esperar, emocion=emocion)


def cancelar_voz_lucia() -> None:
    """Interrumpe inmediatamente cualquier emision sonora de LucIA."""
    _ACCESORES.cancelar_voz_lucia()


# ================================================================== punto de entrada
def main() -> None:
    """Muestra el bloque de terminal con el estado de los accesores."""
    _ACCESORES.bloque_terminal()


if __name__ == "__main__":
    main()
