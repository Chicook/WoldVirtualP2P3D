"""Carga del catalogo unico de STM_QA (``catalogo.json``).

El mismo fichero lo lee la implementacion C# (``csharp/Catalogo.cs``): asi los
codigos de diagnostico y las reglas de convencion no divergen entre las dos
mitades del subsistema. Este modulo solo lo interpreta y lo expone tipado.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import CATALOGO_PATH
from .modelos import CodigoDiagnostico, Regla

#: Extensiones de codigo analizable por defecto.
EXTENSIONES_POR_DEFECTO: Tuple[str, ...] = (".cs",)


def _cargar_json(ruta: Path) -> Dict[str, object]:
    datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    if not isinstance(datos, dict):
        raise ValueError(f"El catalogo no es un objeto JSON: {ruta}")
    return datos


def _regla_desde(datos: Dict[str, object]) -> Regla:
    return Regla(
        id=str(datos.get("id", "")).strip(),
        categoria=str(datos.get("categoria", "convencion")).strip(),
        severidad=str(datos.get("severidad", "INFO")).strip().upper(),
        descripcion=str(datos.get("descripcion", "")).strip(),
        preventivo=str(datos.get("preventivo", "")).strip(),
        patron=str(datos.get("patron", "")),
        extensiones=tuple(str(e).lower() for e in datos.get("extensiones", EXTENSIONES_POR_DEFECTO)),
        excluir=tuple(str(e) for e in datos.get("excluir", [])),
        peso=int(datos.get("peso", 0) or 0),
    )


def _codigo_desde(datos: Dict[str, object]) -> CodigoDiagnostico:
    return CodigoDiagnostico(
        codigo=str(datos.get("codigo", "")).strip().upper(),
        titulo=str(datos.get("titulo", "")).strip(),
        categoria=str(datos.get("categoria", "otro")).strip(),
        severidad=str(datos.get("severidad", "INFO")).strip().upper(),
        preventivo=str(datos.get("preventivo", "")).strip(),
    )


class Catalogo:
    """Vista tipada e inmutable del ``catalogo.json``."""

    def __init__(self, ruta: Optional[Path] = None) -> None:
        self.ruta: Path = Path(ruta) if ruta is not None else CATALOGO_PATH
        self._datos = _cargar_json(self.ruta)
        self.version: str = str(self._datos.get("version", "0.0"))
        self.reglas: Tuple[Regla, ...] = tuple(
            _regla_desde(r) for r in self._datos.get("reglas", []) if isinstance(r, dict)
        )
        self.diagnosticos: Tuple[CodigoDiagnostico, ...] = tuple(
            _codigo_desde(d) for d in self._datos.get("diagnosticos", []) if isinstance(d, dict)
        )
        self._por_codigo: Dict[str, CodigoDiagnostico] = {
            c.codigo: c for c in self.diagnosticos
        }
        self._regex: Dict[str, "re.Pattern[str]"] = {
            r.id: re.compile(r.patron, re.IGNORECASE) for r in self.reglas if r.patron
        }

    # ------------------------------------------------------------- consultas
    def regla(self, id_: str) -> Optional[Regla]:
        for r in self.reglas:
            if r.id == id_:
                return r
        return None

    def diagnostico(self, codigo: str) -> Optional[CodigoDiagnostico]:
        return self._por_codigo.get((codigo or "").upper())

    def patron_compilado(self, id_: str) -> Optional["re.Pattern[str]"]:
        return self._regex.get(id_)

    def reglas_extension(self, extension: str) -> List[Regla]:
        ext = extension.lower()
        return [r for r in self.reglas if ext in r.extensiones]

    def como_diccionario(self) -> Dict[str, object]:
        return {
            "version": self.version,
            "ruta": str(self.ruta),
            "reglas": [
                {"id": r.id, "categoria": r.categoria, "severidad": r.severidad,
                 "descripcion": r.descripcion, "preventivo": r.preventivo,
                 "patron": r.patron, "extensiones": list(r.extensiones),
                 "excluir": list(r.excluir)}
                for r in self.reglas
            ],
            "diagnosticos": [
                {"codigo": c.codigo, "categoria": c.categoria, "severidad": c.severidad,
                 "titulo": c.titulo, "preventivo": c.preventivo}
                for c in self.diagnosticos
            ],
        }


_instancia: Optional[Catalogo] = None


def get_catalogo(recargar: bool = False) -> Catalogo:
    """Devuelve la instancia compartida del catalogo (cacheada)."""
    global _instancia
    if _instancia is None or recargar:
        _instancia = Catalogo()
    return _instancia


__all__ = ["Catalogo", "get_catalogo", "EXTENSIONES_POR_DEFECTO"]
