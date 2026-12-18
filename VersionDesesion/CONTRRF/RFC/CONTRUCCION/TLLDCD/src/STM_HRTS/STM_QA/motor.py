"""Orquestador del subsistema de calidad preventiva STM_QA.

Reune las dos entradas (escaneo de convenciones + ingesta de diagnosticos) en
un unico informe homogeneo y define la **puerta** que bloquea el CI cuando hay
regresiones. Es el punto de entrada que usan la consola ``__main__`` y las
pruebas.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional

from STM_HRTS.utils.add_utils import rutas

from . import escaneo, ingesta
from .catalogo import Catalogo, get_catalogo
from .modelos import ALTA, MEDIA, Diagnostico, InformeCalidad, clasificar

#: Raiz de escaneo por defecto: el codigo C# del visor.
RAICES_POR_DEFECTO: tuple[Path, ...] = (rutas.VSC_DIR,)


class MotorCalidad:
    """Coordina el escaneo de convenciones y la ingesta de diagnosticos."""

    def __init__(
        self,
        raices: Optional[Iterable[Path]] = None,
        catalogo: Optional[Catalogo] = None,
    ) -> None:
        self.raices: List[Path] = [Path(r) for r in (raices if raices is not None else RAICES_POR_DEFECTO)]
        self.catalogo: Catalogo = catalogo or get_catalogo()

    # ------------------------------------------------------------ capacidades
    def escanear(
        self,
        raices: Optional[Iterable[Path]] = None,
        solo_reglas: Optional[Iterable[str]] = None,
    ) -> InformeCalidad:
        """Aplica las reglas de convencion sobre el arbol indicado.

        ``solo_reglas`` acota el barrido a un subconjunto de ids del catalogo;
        lo usa el gate de marcadores de CI para bloquear solo por conflictos
        reales sin arrastrar la deuda abierta de otras reglas.
        """
        objetivo = [Path(r) for r in raices] if raices is not None else self.raices
        filtro = frozenset(solo_reglas) if solo_reglas is not None else None
        resultado = escaneo.escanear_arbol(objetivo, self.catalogo, solo_reglas=filtro)
        informe = InformeCalidad(hallazgos=resultado.hallazgos)
        informe.incompleto = resultado.incompleto
        informe.motivos = list(resultado.motivos)
        informe.resumen = {
            "escaneo": escaneo.resumen(resultado.hallazgos),
            "cobertura": resultado.como_diccionario(),
            "reglas": sorted(filtro) if filtro is not None else None,
        }
        return informe

    def diagnosticos(self, fuentes: Iterable[Path]) -> InformeCalidad:
        """Ingiere uno o varios volcados de diagnosticos de VS Code."""
        diagnosticos: List[Diagnostico] = []
        for fuente in fuentes:
            diagnosticos.extend(ingesta.cargar_diagnosticos(Path(fuente), self.catalogo))
        informe = InformeCalidad(diagnosticos=diagnosticos)
        informe.resumen = {"diagnosticos": ingesta.resumen(diagnosticos)}
        return informe

    def informe(
        self,
        raices: Optional[Iterable[Path]] = None,
        fuentes: Optional[Iterable[Path]] = None,
        solo_reglas: Optional[Iterable[str]] = None,
    ) -> InformeCalidad:
        """Pasada completa: escaneo de convenciones + ingesta de diagnosticos."""
        informe = self.escanear(raices, solo_reglas)
        if fuentes:
            otro = self.diagnosticos(fuentes)
            informe.diagnosticos.extend(otro.diagnosticos)
            informe.resumen["diagnosticos"] = otro.resumen.get("diagnosticos", {})
        informe.resumen["puntos"] = informe.puntos()
        informe.resumen["veredicto"] = informe.veredicto()
        return informe

    # ----------------------------------------------------------------- puerta
    def puerta(
        self,
        raices: Optional[Iterable[Path]] = None,
        fuentes: Optional[Iterable[Path]] = None,
        severidad_minima: str = MEDIA,
        solo_reglas: Optional[Iterable[str]] = None,
    ) -> Dict[str, object]:
        """Paso bloqueante para CI.

        Bloquea si el veredicto agregado alcanza ``severidad_minima`` (por
        defecto MEDIA, es decir, hallazgos de convencion graves o cualquier
        advertencia/error de compilacion ingerido). ``solo_reglas`` acota el
        bloqueo a un subconjunto de ids del catalogo: es el gate de marcadores
        de CI, que no debe arrastrar la deuda abierta de otras reglas.
        """
        filtro = frozenset(solo_reglas) if solo_reglas is not None else None
        informe = self.informe(raices, fuentes, filtro)
        umbral = 60 if severidad_minima == ALTA else 25
        puntos = informe.puntos()
        bloquea = puntos >= umbral
        motivos: List[str] = list(informe.motivos)
        if bloquea:
            motivos.append(
                f"puntuacion {puntos} >= {umbral} ({severidad_minima})"
            )
        gravedad = clasificar(puntos)
        return {
            "bloquea": bloquea,
            "veredicto": gravedad,
            "puntos": puntos,
            "severidad_minima": severidad_minima,
            "reglas": sorted(filtro) if filtro is not None else None,
            "incompleto": informe.incompleto,
            "hallazgos": len(informe.hallazgos),
            "diagnosticos": len(informe.diagnosticos),
            "motivos": motivos,
            "detalle": {
                "escaneo": escaneo.resumen(informe.hallazgos),
                "diagnosticos": ingesta.resumen(informe.diagnosticos),
            },
        }

    # ----------------------------------------------------------------- estado
    def estado(self) -> Dict[str, object]:
        """Panorama del subsistema (catalogo + raices + version)."""
        return {
            "catalogo": str(self.catalogo.ruta),
            "version_catalogo": self.catalogo.version,
            "reglas": len(self.catalogo.reglas),
            "codigos": len(self.catalogo.diagnosticos),
            "raices": [str(r) for r in self.raices],
            "raices_existen": {str(r): r.exists() for r in self.raices},
        }


def informe_a_diccionario(informe: InformeCalidad) -> Dict[str, object]:
    """Serializa un informe para CLI/JSON."""
    return {
        "hallazgos": [
            {"id": h.id, "severidad": h.severidad, "descripcion": h.descripcion,
             "ubicacion": h.origen, "linea": h.linea, "fragmento": h.fragmento,
             "preventivo": h.preventivo}
            for h in informe.hallazgos
        ],
        "diagnosticos": [
            {"codigo": d.codigo, "severidad": d.severidad, "mensaje": d.mensaje,
             "archivo": d.archivo, "linea": d.linea, "conocido": d.conocido,
             "preventivo": d.preventivo}
            for d in informe.diagnosticos
        ],
        "resumen": informe.resumen,
        "puntos": informe.puntos(),
        "veredicto": informe.veredicto(),
        "incompleto": informe.incompleto,
    }


__all__ = ["MotorCalidad", "informe_a_diccionario", "RAICES_POR_DEFECTO"]
