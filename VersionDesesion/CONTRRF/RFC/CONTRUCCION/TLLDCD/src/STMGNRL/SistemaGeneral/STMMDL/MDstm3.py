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
        if not self.DIR_PESOS.is_dir():
            return []
        encontrados: List[Path] = []
        for patron in self.PATRONES:
            encontrados += sorted(self.DIR_PESOS.glob(patron))
        return encontrados

    def publicar(self) -> Dict[str, Any]:
        """Sube el paquete de pesos al nodo."""
        if not self._nodo:
            return {"ok": False, "motivo": "nodo IPFS no disponible"}
        archivos = self.archivos()
        if not archivos:
            return {"ok": False, "motivo": "no hay pesos en .modelos"}
        datos = dict(self._nodo.publicar(archivos))
        if datos.get("ok"):
            logger.info("Pesos publicados en IPFS: %s", datos.get("cid"))
        return datos

    def recuperar(self) -> Dict[str, Any]:
        """Baja el paquete y lo restaura en la carpeta de pesos de LucIA."""
        if not self._nodo:
            return {"ok": False, "motivo": "nodo IPFS no disponible"}
        return dict(self._nodo.recuperar(destino=self.DIR_PESOS))

    def cerrar(self) -> Dict[str, Any]:
        """Publica los pesos y para el daemon."""
        if not self._nodo:
            return {"ok": False, "motivo": "nodo IPFS no disponible"}
        publicacion = self.publicar()
        parada = self._nodo.parar()
        return {
            "ok": bool(publicacion.get("ok")),
            "publicacion": publicacion,
            "daemon": parada,
        }


class LucIAServidor3D:
    """Levanta y conecta el puente TCP de LucIA 3D: Godot <-> nucleo <-> Ollama.

    El servidor real vive en el proyecto Godot, en
    ``lucia3D/GLTF_lucIA/celebro_3D/puente_3D/servidor_lucia.py``. Esta clase lo
    arranca **como proceso** (no bloquea el orquestador), comprueba el puerto y
    habla su protocolo NDJSON: ``consulta`` entra, ``token``/``voz``/``fin``
    salen.

    Con ``ipfs`` y ``comandos`` conecta la arquitectura entera en un sitio:
    servidor + pesos + maquina de comandos.
    """

    #: Ruta del servidor, relativa a la raiz del proyecto Godot.
    RUTA_RELATIVA: Final[Path] = (
        Path("lucia3D") / "GLTF_lucIA" / "celebro_3D" / "puente_3D" / "servidor_lucia.py"
    )
    HOST: Final[str] = "127.0.0.1"

    def __init__(
        self,
        raiz_godot: Optional[Path] = None,
        puerto: int = 8765,
        modelo: str = "",
        voz: bool = True,
        ipfs: Any = None,
        comandos: Any = None,
    ) -> None:
        self.raiz_godot = (
            Path(raiz_godot)
            if raiz_godot
            else SRC_DIR / "MTBGT" / "WoldVirtualP2P3D"
        )
        self.ruta_servidor = self.raiz_godot / self.RUTA_RELATIVA
        self.puerto = int(puerto)
        self.modelo = modelo
        self.voz = voz
        self.ipfs = ipfs
        self.comandos = comandos
        self._proceso: Any = None
        self._log = self.ruta_servidor.parent / "servidor.log"

    @property
    def disponible(self) -> bool:
        """True si el archivo del servidor existe."""
        return self.ruta_servidor.is_file()

    def activo(self, timeout: float = 0.6) -> bool:
        """True si el puerto del servidor acepta conexiones."""
        try:
            with socket.create_connection((self.HOST, self.puerto), timeout=timeout):
                return True
        except OSError:
            return False

    def arrancar(self, esperar: float = 25.0) -> Dict[str, Any]:
        """Lanza el servidor y espera a que abra el puerto."""
        if not self.disponible:
            return {"ok": False, "motivo": f"no existe {self.ruta_servidor}"}
        if self.activo():
            return {"ok": True, "arrancado": False, "motivo": "ya estaba escuchando"}
        argumentos = [sys.executable, str(self.ruta_servidor), "--puerto", str(self.puerto)]
        if self.modelo:
            argumentos += ["--modelo", self.modelo]
        if not self.voz:
            argumentos += ["--sin-voz"]
        try:
            with open(self._log, "ab") as salida:
                self._proceso = subprocess.Popen(
                    argumentos,
                    cwd=str(self.ruta_servidor.parent.parent),
                    stdout=salida,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                )
        except OSError as error:
            return {"ok": False, "motivo": f"no se pudo lanzar: {error}"}
        limite = time.monotonic() + max(1.0, esperar)
        while time.monotonic() < limite:
            if self.activo():
                return {
                    "ok": True,
                    "arrancado": True,
                    "pid": self._proceso.pid,
                    "log": str(self._log),
                }
            if self._proceso.poll() is not None:
                return {
                    "ok": False,
                    "motivo": "el servidor terminó al arrancar",
                    "log": str(self._log),
                }
            time.sleep(0.4)
        return {
            "ok": False,
            "motivo": f"el puerto {self.puerto} no abrió en {esperar:.0f}s",
            "log": str(self._log),
        }

    def consultar(self, texto: str, timeout: float = 180.0) -> Dict[str, Any]:
        """Un turno completo: envía la consulta y devuelve el evento ``fin``."""
        if not self.activo():
            return {"ok": False, "motivo": "el servidor no está escuchando"}
        peticion = json.dumps({"tipo": "consulta", "texto": texto}, ensure_ascii=False) + "\n"
        try:
            with socket.create_connection((self.HOST, self.puerto), timeout=timeout) as conexion:
                conexion.sendall(peticion.encode("utf-8"))
                lector = conexion.makefile("r", encoding="utf-8", errors="replace")
                for linea in lector:
                    limpia = linea.strip()
                    if not limpia:
                        continue
                    try:
                        evento = json.loads(limpia)
                    except ValueError:
                        continue
                    if evento.get("tipo") == "error":
                        return {"ok": False, "motivo": evento.get("mensaje", "")}
                    if evento.get("tipo") == "fin":
                        return {"ok": True, **evento}
        except (OSError, ValueError) as error:
            return {"ok": False, "motivo": str(error)}
        return {"ok": False, "motivo": "el servidor cerró sin enviar 'fin'"}

    def parar(self) -> Dict[str, Any]:
        """Termina el proceso del servidor (si lo lanzamos nosotros)."""
        proceso = self._proceso
        if proceso is None:
            return {"ok": not self.activo(), "detenido": False}
        try:
            proceso.terminate()
            proceso.wait(timeout=8)
        except (OSError, subprocess.TimeoutExpired):
            try:
                proceso.kill()
            except OSError:
                pass
        self._proceso = None
        return {"ok": not self.activo(), "detenido": True}

    def nucleo(self) -> Dict[str, Any]:
        """Estado del núcleo neuronal de LucIA 3D (50 sinapsis, deriva, sesión)."""
        if not self.disponible:
            return {"ok": False, "motivo": "sin servidor"}
        try:
            import importlib

            base = self.ruta_servidor.parent.parent  # celebro_3D
            if str(base) not in sys.path:
                sys.path.insert(0, str(base))
            modulo = importlib.import_module("nucleo.orquestador_lucia")
            return {"ok": True, **modulo.NucleoLucia().estado()}
        except Exception as error:  # noqa: BLE001 - el nucleo es opcional
            return {"ok": False, "motivo": str(error)}

    def estado(self) -> Dict[str, Any]:
        """Servidor + IPFS + comandos: la arquitectura entera en un dict."""
        datos: Dict[str, Any] = {
            "disponible": self.disponible,
            "activo": self.activo(),
            "puerto": self.puerto,
            "ruta": str(self.ruta_servidor),
            "modelo": self.modelo or "(automático)",
            "log": str(self._log),
        }
        if self.ipfs is not None:
            datos["ipfs"] = self.ipfs.estado()
        if self.comandos is not None:
            datos["comandos"] = self.comandos.aprendizaje()
        return datos

    def cerrar(self) -> Dict[str, Any]:
        """Para el servidor y, si hay nodo IPFS, publica los pesos."""
        datos: Dict[str, Any] = {"servidor": self.parar()}
        if self.ipfs is not None:
            datos["ipfs"] = self.ipfs.cerrar()
        return datos
