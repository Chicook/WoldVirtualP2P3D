"""
BLK9STM3 - Registro y despacho de comandos de consola de LucIA.

Que hace:
  - Registra comandos por nombre y alias en un diccionario.
  - Busca un comando exacto o con argumentos y devuelve su funcion.
  - Ejecuta comandos sin propagar excepciones y lista la ayuda disponible.

Eficiencia:
  - `RegistroComandos` mantiene el diccionario y un `IndiceComandos` anidado.
  - El indice guarda las claves ordenadas por longitud. Solo se rehace cuando
    se registra un comando nuevo, no en cada busqueda.
  - La busqueda exacta es directa en el diccionario.

Se puede importar sin ejecutar nada.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Final, List, Optional, Tuple

logger: logging.Logger = logging.getLogger("WoldVirtualP2P3D.CMFG.SBSTM")

ComandoFn = Callable[..., Optional[str]]

__all__: Final[List[str]] = [
    "RegistroComandos",
    "registrar_comando",
    "despachar",
    "es_comando",
    "listar_comandos",
    "ayuda_texto",
]


class RegistroComandos:
    """Registro de comandos con indice de busqueda cacheado."""

    class IndiceComandos:
        """Subrutina de busqueda: nombres ordenados y cacheados."""

        def __init__(self, registro: Dict[str, Dict[str, Any]]) -> None:
            self._registro = registro
            self._claves_cache: Tuple[str, ...] = ()

        def invalidar(self) -> None:
            """Marca el indice como obsoleto tras registrar un comando."""
            self._claves_cache = ()

        def _claves(self) -> Tuple[str, ...]:
            """Devuelve las claves ordenadas, ordenando solo si hace falta."""
            if not self._claves_cache:
                self._claves_cache = tuple(
                    sorted(self._registro.keys(), key=len, reverse=True)
                )
            return self._claves_cache

        def buscar(self, texto: str) -> Tuple[Optional[Dict[str, Any]], str, str]:
            """Resuelve nombre, funcion y argumentos de un texto de comando."""
            limpio = (texto or "").strip()
            if not limpio:
                return None, "", ""
            clave = limpio.lower()

            # Camino rapido: nombre o alias exacto.
            entrada = self._registro.get(clave)
            if entrada is not None:
                return entrada, clave, ""

            # Nombre seguido de argumentos; usa el indice cacheado.
            for cmd in self._claves():
                if clave.startswith(cmd + " "):
                    return self._registro[cmd], cmd, limpio[len(cmd):].strip()

            # Ultimo recurso: primera palabra como nombre.
            partes = limpio.split(None, 1)
            if partes:
                nombre = partes[0].lower()
                entrada = self._registro.get(nombre)
                if entrada is not None:
                    args = partes[1].strip() if len(partes) > 1 else ""
                    return entrada, nombre, args
            return None, "", ""

    def __init__(self, registro: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
        self._registro: Dict[str, Dict[str, Any]] = registro if registro is not None else {}
        self._indice = self.IndiceComandos(self._registro)

    def registrar_comando(
        self,
        nombre: str,
        funcion: ComandoFn,
        ayuda: str = "",
        alias: Optional[List[str]] = None,
    ) -> None:
        """Registra un comando. Los alias apuntan a la misma funcion."""
        entrada = {"funcion": funcion, "ayuda": ayuda or "(sin ayuda)"}
        self._registro[nombre.lower()] = entrada
        for a in alias or []:
            self._registro[a.lower()] = entrada
        self._indice.invalidar()

    def buscar(self, texto: str) -> Tuple[Optional[Dict[str, Any]], str, str]:
        """Busca un comando sin ejecutarlo."""
        return self._indice.buscar(texto)

    def despachar(self, texto: str, contexto: Any = None) -> Optional[str]:
        """Ejecuta el comando si coincide; nunca lanza excepcion."""
        entrada, cmd, args = self.buscar(texto)
        if not entrada:
            return None
        try:
            return entrada["funcion"](args, contexto)
        except Exception as exc:
            logger.warning("[comandos] '%s' fallo: %s", cmd, exc)
            return f"[comando] error: {exc}"

    def es_comando(self, texto: str) -> bool:
        """Indica si el texto empieza por un comando registrado."""
        entrada, _, _ = self.buscar(texto)
        return entrada is not None

    def listar_comandos(self) -> List[Dict[str, str]]:
        """Lista los comandos sin repetir la misma ayuda."""
        vistos: Dict[str, str] = {}
        for nombre, entrada in self._registro.items():
            vistos.setdefault(entrada["ayuda"], nombre)
        return [
            {"comando": nombre, "ayuda": ayuda}
            for ayuda, nombre in sorted(vistos.items(), key=lambda kv: kv[1])
        ]

    def ayuda_texto(self) -> str:
        """Devuelve la lista de comandos en texto para la consola."""
        lineas = ["Comandos registrados:"]
        for comando in self.listar_comandos():
            lineas.append(f"  {comando['comando']:<18} {comando['ayuda']}")
        return "\n".join(lineas)


# El diccionario compartido conserva la compatibilidad con `_REGISTRO`.
_REGISTRO: Dict[str, Dict[str, Any]] = {}
_GESTOR = RegistroComandos(_REGISTRO)


def registrar_comando(
    nombre: str,
    funcion: ComandoFn,
    ayuda: str = "",
    alias: Optional[List[str]] = None,
) -> None:
    """Registra un comando. Los alias apuntan a la misma funcion."""
    _GESTOR.registrar_comando(nombre, funcion, ayuda, alias)


def _buscar_entrada(texto: str) -> Tuple[Optional[Dict[str, Any]], str, str]:
    """Busca la entrada, el comando y los argumentos de un texto."""
    return _GESTOR.buscar(texto)


def despachar(texto: str, contexto: Any = None) -> Optional[str]:
    """Ejecuta el comando si el texto coincide con un nombre registrado."""
    return _GESTOR.despachar(texto, contexto)


def es_comando(texto: str) -> bool:
    """Indica si el texto coincide con un comando registrado."""
    return _GESTOR.es_comando(texto)


def listar_comandos() -> List[Dict[str, str]]:
    """Lista los comandos registrados y su ayuda."""
    return _GESTOR.listar_comandos()


def ayuda_texto() -> str:
    """Devuelve el texto de ayuda de todos los comandos."""
    return _GESTOR.ayuda_texto()
