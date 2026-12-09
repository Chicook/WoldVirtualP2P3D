"""Ingesta de diagnosticos de VS Code / Roslyn para STM_QA.

Normaliza el volcado que exporta la extension C# de VS Code (un array JSON con
``resource``, ``code``, ``severity``, ``message``, ``startLineNumber``...) a una
lista de ``Diagnostico`` homogenea. Cada diagnostico se contrasta con el
catalogo para adjuntar su **guia preventiva**: el objetivo no es listar errores
sino saber que convencion evitar para no volver a introducirlos.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .catalogo import Catalogo, get_catalogo
from .modelos import ALTA, BAJA, INFO, MEDIA, Diagnostico

#: Severidad numérica del volcado (bitflags de la extension C#).
#: 8 = error, 4 = warning, 2 = informacion, 1 = oculto.
MAPA_SEVERIDAD_NUM: Dict[int, str] = {8: ALTA, 4: MEDIA, 2: INFO, 1: INFO}

#: Severidad textual (por si el volcado la trae como cadena).
MAPA_SEVERIDAD_TEXTO: Dict[str, str] = {
    "error": ALTA, "warning": MEDIA, "warn": MEDIA,
    "info": INFO, "information": INFO, "hint": BAJA, "hidden": INFO,
}

#: Claves donde puede venir cada dato (tolerante a variantes de la extension).
_CLAVES_FICHERO = ("resource", "file", "uri", "path", "fileName")
_CLAVES_LINEA = ("startLineNumber", "line", "startLine", "lineNumber")
_CLAVES_COLUMNA = ("startColumn", "column", "col", "startCol")


def normalizar_severidad(valor: Any) -> str:
    """Traduce la severidad cruda (int o str) a una de las de STM_QA."""
    if isinstance(valor, bool):  # bool es subclase de int: descartarlo primero
        return INFO
    if isinstance(valor, int):
        return MAPA_SEVERIDAD_NUM.get(valor, INFO)
    texto = str(valor or "").strip().lower()
    if texto.isdigit():
        return MAPA_SEVERIDAD_NUM.get(int(texto), INFO)
    return MAPA_SEVERIDAD_TEXTO.get(texto, INFO)


def _primero(datos: Dict[str, Any], claves: tuple) -> Any:
    for clave in claves:
        if clave in datos and datos[clave] not in (None, ""):
            return datos[clave]
    return None


def _a_diagnostico(datos: Dict[str, Any], catalogo: Catalogo, origen: str) -> Diagnostico:
    codigo = str(_primero(datos, ("code", "Code", "id")) or "").upper()
    ficha = catalogo.diagnostico(codigo)
    linea = _primero(datos, _CLAVES_LINEA)
    columna = _primero(datos, _CLAVES_COLUMNA)
    return Diagnostico(
        codigo=codigo or "(sin-codigo)",
        severidad=normalizar_severidad(_primero(datos, ("severity", "Severity"))),
        mensaje=str(_primero(datos, ("message", "Message", "text")) or "").strip(),
        archivo=str(_primero(datos, _CLAVES_FICHERO) or "").strip(),
        linea=int(linea or 0),
        columna=int(columna or 0),
        origen=origen,
        conocido=ficha is not None,
        preventivo=ficha.preventivo if ficha else "",
    )


def _lista_diagnosticos(datos: Any) -> List[Dict[str, Any]]:
    """Extrae la lista de diagnosticos de las formas JSON admitidas."""
    if isinstance(datos, list):
        return [d for d in datos if isinstance(d, dict)]
    if isinstance(datos, dict):
        for clave in ("diagnostics", "Diagnostics", "items", "entries", "problems"):
            valor = datos.get(clave)
            if isinstance(valor, list):
                return [d for d in valor if isinstance(d, dict)]
    return []


def cargar_diagnosticos(ruta: Path, catalogo: Optional[Catalogo] = None) -> List[Diagnostico]:
    """Lee un volcado JSON y devuelve los diagnosticos normalizados.

    Admite un array plano o un objeto con una lista bajo ``diagnostics``.
    """
    cat = catalogo or get_catalogo()
    ruta = Path(ruta)
    datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    return [
        _a_diagnostico(entrada, cat, origen=str(ruta))
        for entrada in _lista_diagnosticos(datos)
    ]


def resumen(diagnosticos: List[Diagnostico]) -> Dict[str, object]:
    """Cuenta diagnosticos por severidad, por codigo y detecta los no catalogados."""
    por_severidad: Dict[str, int] = {}
    por_codigo: Dict[str, int] = {}
    desconocidos: Dict[str, int] = {}
    for d in diagnosticos:
        por_severidad[d.severidad] = por_severidad.get(d.severidad, 0) + 1
        por_codigo[d.codigo] = por_codigo.get(d.codigo, 0) + 1
        if not d.conocido:
            desconocidos[d.codigo] = desconocidos.get(d.codigo, 0) + 1
    return {
        "total": len(diagnosticos),
        "por_severidad": por_severidad,
        "por_codigo": dict(sorted(por_codigo.items(), key=lambda kv: (-kv[1], kv[0]))),
        "no_catalogados": desconocidos,
    }


__all__ = [
    "cargar_diagnosticos", "normalizar_severidad", "resumen",
    "MAPA_SEVERIDAD_NUM", "MAPA_SEVERIDAD_TEXTO",
]
