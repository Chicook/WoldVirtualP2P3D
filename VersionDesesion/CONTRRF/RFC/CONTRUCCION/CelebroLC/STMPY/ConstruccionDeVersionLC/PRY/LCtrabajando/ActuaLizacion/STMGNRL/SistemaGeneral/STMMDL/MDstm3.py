"""[ES] Módulo de comandos autónomos, planificación, IPFS y servidor 3D de LucIA.
[EN] LucIA autonomous commands, planning, IPFS, and 3D server module.

[ES]
Proporciona cuatro componentes independientes y listos para importar:
  - ``LucIAComandos``: Máquina de comandos autónomos (RFPRMN) basada en utilidad.
  - ``LucIAPlanificador``: Planificación con señal neuronal y presupuesto de tiempo.
  - ``LucIAIPFS``: Publicación y recuperación de pesos en nodo IPFS (``STMIPFS``).
  - ``LucIAServidor3D``: Puente TCP/NDJSON hacia el servidor 3D de Godot.

Uso básico de importación / Basic import usage:
    from STMMDL.MDstm3 import (
        LucIAComandos,
        LucIAPlanificador,
        LucIAIPFS,
        LucIAServidor3D,
    )

[EN]
Provides four standalone, import-ready components:
  - ``LucIAComandos``: Utility-driven autonomous command machine (RFPRMN).
  - ``LucIAPlanificador``: Planning with neural signal and time budget.
  - ``LucIAIPFS``: Weight publishing and recovery on IPFS node (``STMIPFS``).
  - ``LucIAServidor3D``: TCP/NDJSON bridge to the Godot 3D server.
"""

from __future__ import annotations

import json
import logging
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Final, List, Optional, Tuple

__all__ = [
    "LucIAComandos",
    "LucIAPlanificador",
    "LucIAIPFS",
    "LucIAServidor3D",
]

logger = logging.getLogger("WoldVirtualP2P3D.STMGNRL.LucIAComandos")

# --------------------------------------------------------------------------- #
# [ES] Valores por defecto seguros para importación aislada                   #
# [EN] Safe default values for standalone/isolated import                     #
# --------------------------------------------------------------------------- #
_RFPRMN_DISPONIBLE: bool = False
_RFPRMN: Any = None
importar_agente: Optional[Callable[[], Any]] = None

SRC_DIR: Path = Path(__file__).resolve().parents[3]
CONTRRF_DIR: Path = Path(__file__).resolve().parents[5]


class LucIAComandos:
    """LucIA usando su propia maquina de comandos (RFPRMN) sin humano.

    Cada comando se ejecuta solo si la decision matematica del agente lo
    autoriza (`utilidad >= umbral`), calculada con el deficit de deuda, la
    urgencia, el exito previo y el coste. El cierre tambien se decide asi: no
    se cierra mientras haya un flujo abierto o trabajo pendiente.
    """

    def __init__(self, umbral: float = 0.55) -> None:
        self._agente: Any = None
        if not _RFPRMN_DISPONIBLE or _RFPRMN is None:
            logger.debug("RFPRMN no disponible: LucIA se queda sin comandos.")
            return
        clase = importar_agente() if importar_agente else None
        if clase is None:
            logger.debug("AgenteRFPRMN no importable.")
            return
        try:
            self._agente = clase(umbral=umbral)
        except Exception as err:  # noqa: BLE001 - nunca romper el arranque
            logger.debug("No se pudo crear el agente: %s", err)

    @property
    def disponible(self) -> bool:
        """True si LucIA puede lanzar comandos."""
        return self._agente is not None

    def __getattr__(self, nombre: str) -> Any:
        """Expone todos los comandos del agente como metodos."""
        agente = self.__dict__.get("_agente")
        if agente is None or not hasattr(agente, nombre):
            raise AttributeError(nombre)
        return getattr(agente, nombre)

    def comando(self, nombre: str, ruta: Optional[str] = None) -> bool:
        """Ejecuta un comando por nombre si la utilidad lo permite."""
        if not self._agente:
            return False
        return bool(self._agente.ejecutar(nombre, ruta))

    def utilidad(self, nombre: str, ruta: Optional[str] = None) -> float:
        """Utilidad calculada de un comando (0-1) sobre ese archivo."""
        if not self._agente:
            return 0.0
        return float(
            self._agente.utilidad(
                nombre,
                self._agente.analizar(ruta) if ruta else {},
            )[0]
        )

    def cerrar(self) -> bool:
        """Cierra la maquina de comandos solo si la decision lo autoriza."""
        if not self._agente:
            return False
        autorizado, valor, motivo = self._agente.desea_cerrar()
        logger.info(
            "LucIA cierre: %s (%.3f, %s)",
            "si" if autorizado else "no",
            valor,
            motivo,
        )
        return bool(self._agente.cerrar_si_procede())

    def ciclo(self, rutas: List[str]) -> Dict[str, Any]:
        """Ciclo autonomo: salud, probar, partir/refactorizar/comentar, informe."""
        if not self._agente:
            return {"acciones": [], "cerrado": False, "motivo": "RFPRMN no disponible"}
        return dict(self._agente.ciclo(rutas))


class LucIAPlanificador:
    """Planifica los comandos con dos señales mas: su red y el tiempo.

    - **Prediccion de la red** (quinta senal de la utilidad): cuanto respalda
      LucIA una accion segun lo que ha aprendido (memoria del seq2seq y pasos de
      su red, encogida hacia 0.5 cuando aun sabe poco).
    - **Presupuesto de tiempo**: cada accion lleva un coste estimado en segundos
      y la sesion tiene un maximo; lo que no cabe se descarta y el ciclo se
      corta cuando se agota, en vez de quedarse minutos bloqueado.
    """

    def __init__(
        self,
        presupuesto_segundos: float = 300.0,
        umbral: float = 0.55,
    ) -> None:
        self._agente: Any = None
        clase = importar_agente() if importar_agente else None
        if clase is not None:
            try:
                self._agente = clase(
                    umbral=umbral,
                    presupuesto_segundos=presupuesto_segundos,
                )
            except Exception as err:  # noqa: BLE001 - nunca romper el arranque
                logger.debug("No se pudo crear el planificador: %s", err)

    @property
    def disponible(self) -> bool:
        """True si hay agente con el que planificar."""
        return self._agente is not None

    def senal_red(self, ruta: str) -> float:
        """Prediccion de LucIA para ese archivo (0-1; 0.5 si no hay agente)."""
        if not self._agente:
            return 0.5
        try:
            contenido = Path(ruta).read_text(encoding="utf-8-sig")
        except OSError:
            contenido = ""
        return float(self._agente.senal_red(contenido))

    def estimar(self, comando: str, ruta: Optional[str] = None) -> float:
        """Segundos estimados del comando sobre ese archivo."""
        if not self._agente:
            return 0.0
        analisis = self._agente.analizar(ruta) if ruta else {}
        return float(self._agente.estimar_tiempo(comando, analisis))

    def restante(self) -> float:
        """Segundos que quedan del presupuesto de la sesion."""
        return float(self._agente.restante()) if self._agente else 0.0

    def exito(self, comando: str) -> float:
        """Calidad media conseguida por ese comando (0.5 si aun no hay datos).

        No cuenta aciertos: cada intento aporta la nota que dio la red de LucIA
        al aplicarlo, asi que una accion que sale a medias pesa menos.
        """
        return float(self._agente.exito_previo(comando)) if self._agente else 0.5

    def aprendizaje(self) -> Dict[str, Dict[str, float]]:
        """Lo aprendido por comando: calidad media e intentos de la sesion."""
        if not self._agente:
            return {}
        historial = getattr(self._agente, "historial", {})
        return {
            accion: {
                "calidad_media": round(self._agente.exito_previo(accion), 3),
                "intentos": int(historial.get(accion, [0.0, 0])[1]),
            }
            for accion in sorted(historial)
        }

    def plan(
        self,
        rutas: List[str],
        acciones: Tuple[str, ...] = ("partir", "refactorizar", "comentar", "informe"),
    ) -> List[Dict[str, Any]]:
        """Ordena las acciones por **utilidad por segundo** y marca las que caben."""
        if not self._agente:
            return []
        filas: List[Dict[str, Any]] = []
        for ruta in rutas:
            analisis = self._agente.analizar(ruta)
            for accion in acciones:
                valor, senales = self._agente.utilidad(accion, analisis)
                segundos = self._agente.estimar_tiempo(accion, analisis)
                filas.append({
                    "ruta": str(ruta),
                    "accion": accion,
                    "utilidad": valor,
                    "segundos": segundos,
                    "eficiencia": round(valor / max(segundos, 1.0), 4),
                    "red": senales["red"],
                    "cabe": segundos <= self._agente.restante(),
                })
        return sorted(
            filas,
            key=lambda fila: (not fila["cabe"], -fila["eficiencia"]),
        )

    def ejecutar(self, rutas: List[str]) -> Dict[str, Any]:
        """Ciclo autonomo con presupuesto de tiempo."""
        if not self._agente:
            return {"acciones": [], "cerrado": False, "motivo": "sin agente"}
        return dict(self._agente.ciclo(rutas))

    def cerrar(self) -> bool:
        """Cierra solo si la decision matematica lo autoriza."""
        if not self._agente:
            return False
        return bool(self._agente.cerrar_si_procede())


class LucIAIPFS:
    """Conecta el nodo IPFS con los pesos de LucIA y su maquina de comandos.

    El nodo vive en ``STMIPFS/nodo`` (binario, repositorio, daemon, cliente y
    pesos). Esta clase pone encima lo que necesita LucIA:

    - ``asegurar()``: deja el nodo listo (descarga Kubo si falta, inicializa el
      repositorio y arranca el daemon) y, si no hay pesos locales, los recupera.
    - ``publicar()``: empaqueta los pesos (red, agente, seq2seq) y los sube.
    - ``recuperar()``: los baja, verifica el SHA-256 y los deja en ``.modelos``.
    - ``cerrar()``: publica y para el daemon.
    """

    #: Carpeta de pesos que produce STM_RFPRMN.
    DIR_PESOS: Final[Path] = CONTRRF_DIR / "STM_RFC" / "STM_RFPRMN" / ".modelos"
    #: Archivos de estado que viajan en el paquete.
    PATRONES: Final[Tuple[str, ...]] = ("lucia_rn_*.pkl", "agente.json", "seq2seq.json")

    def __init__(self, arrancar: bool = False) -> None:
        self._nodo: Any = None
        try:
            from STMIPFS.nodo import NodoIPFS

            self._nodo = NodoIPFS(descargar=True)
        except Exception as err:  # noqa: BLE001 - IPFS es opcional
            logger.debug("Nodo IPFS no disponible: %s", err)
        if arrancar:
            self.asegurar()

    @property
    def disponible(self) -> bool:
        """True si el paquete del nodo se pudo cargar."""
        return self._nodo is not None

    def asegurar(self) -> Dict[str, Any]:
        """Deja el nodo listo y recupera los pesos si faltan localmente."""
        if not self._nodo:
            return {"ok": False, "motivo": "nodo IPFS no disponible"}
        resultado = dict(self._nodo.asegurar())
        if resultado.get("ok") and not self.archivos():
            recuperado = self.recuperar()
            resultado["pesos_recuperados"] = recuperado.get("archivos", [])
        return resultado

    def estado(self) -> Dict[str, Any]:
        """Estado del nodo más la carpeta de pesos de LucIA."""
        if not self._nodo:
            return {"disponible": False, "pesos": []}
        datos = dict(self._nodo.estado())
        datos["disponible"] = True
        datos["pesos"] = [archivo.name for archivo in self.archivos()]
        return datos

    def archivos(self) -> List[Path]:
        """Archivos de pesos que existen ahora mismo."""
