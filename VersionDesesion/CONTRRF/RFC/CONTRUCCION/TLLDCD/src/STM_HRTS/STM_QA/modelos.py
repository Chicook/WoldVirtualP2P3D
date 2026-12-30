"""Modelos de datos compartidos por el subsistema STM_QA.

Tipos inmutables y funciones puras de puntuacion/clasificacion. Ningun modulo
de STM_QA define sus propias estructuras: todo pasa por aqui para que el
informe, los hallazgos y los diagnosticos sean homogeneos y testeables.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# --- severidades, de mayor a menor gravedad -------------------------------
ALTA = "ALTA"
MEDIA = "MEDIA"
BAJA = "BAJA"
INFO = "INFO"
LIMPIO = "LIMPIO"

ORDEN_SEVERIDAD: Tuple[str, ...] = (ALTA, MEDIA, BAJA, INFO)

#: Peso por defecto de cada severidad cuando la regla no fija el suyo.
PESO_SEVERIDAD: Dict[str, int] = {ALTA: 40, MEDIA: 15, BAJA: 5, INFO: 0}


@dataclass(frozen=True)
class Regla:
    """Una convencion del proyecto expresada como expresion regular."""

    id: str
    categoria: str
    severidad: str
    descripcion: str
    preventivo: str = ""
    patron: str = ""
    extensiones: Tuple[str, ...] = (".cs",)
    excluir: Tuple[str, ...] = ()
    peso: int = 0

    def peso_efectivo(self) -> int:
        return self.peso or PESO_SEVERIDAD.get(self.severidad, 0)


@dataclass(frozen=True)
class CodigoDiagnostico:
    """Ficha de un codigo de Roslyn (CS*, CA*, IDE*) con su guia preventiva."""

    codigo: str
    titulo: str
    categoria: str
    severidad: str
    preventivo: str = ""


@dataclass(frozen=True)
class Diagnostico:
    """Una entrada normalizada de un volcado de la extension C# de VS Code."""

    codigo: str
    severidad: str
    mensaje: str
    archivo: str = ""
    linea: int = 0
    columna: int = 0
    origen: str = ""
    conocido: bool = False
    preventivo: str = ""

    def como_texto(self) -> str:
        ubicacion = self.archivo or "(sin fichero)"
        if self.linea:
            ubicacion = f"{ubicacion}:{self.linea}"
        guia = f"  ->  {self.preventivo}" if self.preventivo else ""
        marca = "" if self.conocido else "  [codigo no catalogado]"
        return f"[{self.severidad}] {self.codigo}  {ubicacion}  {self.mensaje}{marca}{guia}"


@dataclass(frozen=True)
class HallazgoCalidad:
    """Coincidencia de una regla de convencion sobre el codigo fuente."""

    id: str
    severidad: str
    descripcion: str
    origen: str = ""
    linea: int = 0
    fragmento: str = ""
    preventivo: str = ""

    def como_texto(self) -> str:
        ubicacion = self.origen or "(memoria)"
        if self.linea:
            ubicacion = f"{ubicacion}:{self.linea}"
        guia = f"  ->  {self.preventivo}" if self.preventivo else ""
        return f"[{self.severidad}] {self.id}  {ubicacion}  {self.descripcion}{guia}"


@dataclass
class ResultadoEscaneo:
    """Hallazgos de un barrido junto con las senales de cobertura del inventario.

    ``incompleto`` es la senal que exige el gate (plan §9.3): si el inventario
    supera el limite de ficheros, el barrido se trunca y el informe NUNCA debe
    presentarse como "sin conflictos".
    """

    hallazgos: List[HallazgoCalidad] = field(default_factory=list)
    inventario: int = 0
    limite: int = 0
    incompleto: bool = False
    motivos: List[str] = field(default_factory=list)

    def como_diccionario(self) -> Dict[str, object]:
        return {
            "inventario": self.inventario,
            "limite": self.limite,
            "incompleto": self.incompleto,
            "motivos": list(self.motivos),
        }


@dataclass
class InformeCalidad:
    """Resultado agregado de una pasada del motor de calidad."""

    hallazgos: List[HallazgoCalidad] = field(default_factory=list)
    diagnosticos: List[Diagnostico] = field(default_factory=list)
    resumen: Dict[str, object] = field(default_factory=dict)
    incompleto: bool = False
    motivos: List[str] = field(default_factory=list)

    def puntos(self) -> int:
        total = sum(r.peso_efectivo() for r in (_regla_de(h) for h in self.hallazgos))
        total += sum(PESO_SEVERIDAD.get(d.severidad, 0) for d in self.diagnosticos)
        return total

    def veredicto(self) -> str:
        return clasificar(self.puntos())


def _regla_de(hallazgo: HallazgoCalidad) -> Regla:
    """Reconstruye el peso de un hallazgo a partir de su severidad."""
    return Regla(hallazgo.id, "convencion", hallazgo.severidad, hallazgo.descripcion)


def puntuar(hallazgos: List[HallazgoCalidad]) -> int:
    """Suma los pesos efectivos de una lista de hallazgos."""
    return sum(_regla_de(h).peso_efectivo() for h in hallazgos)


def clasificar(puntos: int) -> str:
    """Traduce una puntuacion a un veredicto cualitativo."""
    if puntos >= 60:
        return ALTA
    if puntos >= 25:
        return MEDIA
    if puntos > 0:
        return BAJA
    return LIMPIO


__all__ = [
    "ALTA", "MEDIA", "BAJA", "INFO", "LIMPIO", "ORDEN_SEVERIDAD", "PESO_SEVERIDAD",
    "Regla", "CodigoDiagnostico", "Diagnostico", "HallazgoCalidad",
    "ResultadoEscaneo", "InformeCalidad", "puntuar", "clasificar",
]
