"""Motor de escaneo estatico preventivo de STM_QA.

Recorre el codigo C# del visor aplicando las reglas de convencion del catalogo.
No es un analizador de flujo: es un **guardián de convenciones** que delata, en
el arbol fuente, los mismos antipatrones que la compilacion y los analizadores
de Roslyn senalan despues (``new HttpClient`` directo -> agotamiento de puertos,
``catch`` vacio sin marca -> errores silenciados, ``async void`` sin ``try`` ->
excepcion no capturada). Detectarlos pronto evita el parche tardio.

Es pura lectura: no modifica ni ejecuta nada.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Tuple

from .catalogo import Catalogo, get_catalogo
from .modelos import HallazgoCalidad

#: Tamano maximo de fichero que se inspecciona.
LIMITE_BYTES = 1024 * 1024
#: Longitud maxima del fragmento guardado como evidencia.
LARGO_FRAGMENTO = 160

#: Directorios que nunca se recorren (artefactos, dependencias, caches).
DIRS_IGNORADOS = frozenset({
    ".git", "node_modules", "bin", "obj", ".vs", ".idea", "dist", "build",
    "__pycache__", ".pytest_cache", ".ruff_cache",
})

#: Comentarios C# (de bloque y de linea).
_RE_COMENTARIOS = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
_RE_CATCH = re.compile(r"\bcatch\b")
_RE_ASYNC_VOID = re.compile(r"\basync\s+void\b")
_RE_TRY = re.compile(r"\btry\b")
#: Indicios de que un metodo async void ya lleva guarda de reentrada.
_RE_REENTRADA = re.compile(r"(Interlocked|_enCurso|_ejecutando|reentrada|reentrant)", re.IGNORECASE)

#: Subcadenas de ruta que excluyen un fichero del escaneo.
#: ``Actualizaciones`` guarda copias congeladas de releases antiguas y
#: ``WoldVirtual3DP2P3D/Desarrollo`` la vista previa congelada del visor: ninguna
#: se escanea porque no son codigo vivo del visor ni entran en el binario.
_RUTAS_EXCLUIDAS: Tuple[str, ...] = (
    "/tests/",
    "/bin/",
    "/obj/",
    "/actualizaciones/",
    "STM_QA/csharp",
    "woldvirtual3dp2p3d/desarrollo/",
)


def _aplanar(texto: str) -> str:
    limpio = " ".join(texto.strip().split())
    return limpio[:LARGO_FRAGMENTO]


def _linea_de(texto: str, posicion: int) -> int:
    return texto.count("\n", 0, posicion) + 1


def _cuerpo_llaves(texto: str, posicion_llave: int) -> Optional[Tuple[str, int]]:
    """Dado el indice de un ``{``, devuelve ``(cuerpo, indice_cierre)``.

    Emparejamiento de llaves por profundidad; ignora el contenido de cadenas de
    forma aproximada (suficiente para localizar el cuerpo de un bloque). Si el
    bloque no cierra, devuelve ``None``.
    """
    profundidad = 0
    i = posicion_llave
    en_cadena = False
    while i < len(texto):
        c = texto[i]
        if en_cadena:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                en_cadena = False
        elif c == '"':
            en_cadena = True
        elif c == "{":
            profundidad += 1
        elif c == "}":
            profundidad -= 1
            if profundidad == 0:
                return texto[posicion_llave + 1:i], i
        i += 1
    return None


def _catch_sin_documentar(cuerpo: str) -> bool:
    """True si el bloque no tiene sentencias ni comentario que explique la omision.

    Un ``catch`` vacio es legitimo si declara su intencion (cualquier comentario
    basta). Solo se delata cuando esta *completamente* vacio: es el caso que se
    confunde con una omision accidental.
    """
    if _RE_COMENTARIOS.search(cuerpo):
        return False
    return not cuerpo.strip()


def _hallazgo(base: HallazgoCalidad, origen: str, linea: int, fragmento: str) -> HallazgoCalidad:
    return HallazgoCalidad(
        id=base.id, severidad=base.severidad, descripcion=base.descripcion,
        origen=origen, linea=linea, fragmento=fragmento, preventivo=base.preventivo,
    )


# --------------------------------------------------------------- reglas simples
def escanear_httpclient(texto: str, origen: str, patron: "re.Pattern[str]", base: HallazgoCalidad) -> List[HallazgoCalidad]:
    """Instanciacion directa de HttpClient."""
    hallazgos: List[HallazgoCalidad] = []
    for numero, linea in enumerate(texto.splitlines(), start=1):
        if patron.search(linea):
            hallazgos.append(_hallazgo(base, origen, numero, _aplanar(linea)))
    return hallazgos


def escanear_tunel_fuera_motor(texto: str, origen: str, patron: "re.Pattern[str]", base: HallazgoCalidad) -> List[HallazgoCalidad]:
    """Plantillas de lanzamiento de tunel efimero fuera del motor unificado.

    El unico lugar legitimo para las plantillas de proveedor (argumentos de ssh
    y cloudflared) es ``CatalogoProveedoresTunel.cs``. Volver a escribir esas
    cadenas en otro motor rompe la fuente unica (hallazgo H-08): por eso el
    patron se busca linea a linea y el propio catalogo se excluye por nombre.
    """
    hallazgos: List[HallazgoCalidad] = []
    for numero, linea in enumerate(texto.splitlines(), start=1):
        if patron.search(linea):
            hallazgos.append(_hallazgo(base, origen, numero, _aplanar(linea)))
    return hallazgos


def escanear_catch_vacio(texto: str, origen: str, base: HallazgoCalidad) -> List[HallazgoCalidad]:
    """Bloques ``catch`` con cuerpo vacio que no declaran su intencion."""
    hallazgos: List[HallazgoCalidad] = []
    for coincidencia in _RE_CATCH.finditer(texto):
        llave = texto.find("{", coincidencia.end())
        if llave == -1:
            continue
        cuerpo = _cuerpo_llaves(texto, llave)
        if cuerpo is None:
            continue
        contenido, _ = cuerpo
        if _catch_sin_documentar(contenido):
            hallazgos.append(_hallazgo(base, origen, _linea_de(texto, coincidencia.start()), _aplanar(texto[coincidencia.start():llave + 40])))
    return hallazgos


def escanear_async_void(texto: str, origen: str, base: HallazgoCalidad) -> List[HallazgoCalidad]:
    """Metodos ``async void`` sin ``try`` en el cuerpo."""
    hallazgos: List[HallazgoCalidad] = []
    for coincidencia in _RE_ASYNC_VOID.finditer(texto):
        llave = texto.find("{", coincidencia.end())
        if llave == -1:
            continue
        cuerpo = _cuerpo_llaves(texto, llave)
        if cuerpo is None:
            continue
        contenido, _ = cuerpo
        if _RE_TRY.search(contenido):
            continue
        nota = " (con guarda)" if _RE_REENTRADA.search(contenido) else ""
        hallazgos.append(
            _hallazgo(base, origen, _linea_de(texto, coincidencia.start()),
                      _aplanar(texto[coincidencia.start():llave + 40]) + nota)
        )
    return hallazgos


#: Implementacion de cada regla, por id del catalogo.
_IMPLEMENTACIONES = {
    "QA-HTTPCLIENTE-DIRECTO": "httpclient",
    "QA-CATCH-VACIO": "catch",
    "QA-ASYNC-VOID": "asyncvoid",
    "QA-TUNEL-MOTOR-UNICO": "tunel",
}


def _aplicar_reglas(texto: str, origen: str, catalogo: Catalogo) -> List[HallazgoCalidad]:
    hallazgos: List[HallazgoCalidad] = []
    for regla in catalogo.reglas:
        if Path(origen).suffix.lower() not in regla.extensiones:
            continue
        if Path(origen).name in regla.excluir:
            continue
        base = HallazgoCalidad(regla.id, regla.severidad, regla.descripcion, preventivo=regla.preventivo)
        clase = _IMPLEMENTACIONES.get(regla.id)
        if clase == "httpclient":
            patron = catalogo.patron_compilado(regla.id)
            if patron is not None:
                hallazgos.extend(escanear_httpclient(texto, origen, patron, base))
        elif clase == "catch":
            hallazgos.extend(escanear_catch_vacio(texto, origen, base))
        elif clase == "asyncvoid":
            hallazgos.extend(escanear_async_void(texto, origen, base))
        elif clase == "tunel":
            patron = catalogo.patron_compilado(regla.id)
            if patron is not None:
                hallazgos.extend(escanear_tunel_fuera_motor(texto, origen, patron, base))
    return hallazgos


def analizar_fichero(ruta: Path, catalogo: Optional[Catalogo] = None) -> List[HallazgoCalidad]:
    """Analiza un unico fichero C# con las reglas de convencion."""
    cat = catalogo or get_catalogo()
    ruta = Path(ruta)
    try:
        if not ruta.is_file() or ruta.stat().st_size > LIMITE_BYTES:
            return []
        datos = ruta.read_bytes()
    except OSError:
        return []
    if b"\x00" in datos[:4096]:
        return []
    texto = datos.decode("utf-8", errors="replace")
    return _aplicar_reglas(texto, str(ruta), cat)


def _ruta_excluida(ruta: Path) -> bool:
    texto = str(ruta).replace("\\", "/").lower()
    return any(marca.lower() in texto for marca in _RUTAS_EXCLUIDAS)


def escanear_arbol(
    raices: Sequence[Path],
    catalogo: Optional[Catalogo] = None,
    limite_ficheros: int = 20000,
) -> List[HallazgoCalidad]:
    """Recorre uno o varios arboles y aplica las reglas de convencion al C#."""
    cat = catalogo or get_catalogo()
    hallazgos: List[HallazgoCalidad] = []
    vistos = 0
    for raiz in raices:
        raiz = Path(raiz)
        if raiz.is_file():
            hallazgos.extend(analizar_fichero(raiz, cat))
            continue
        if not raiz.is_dir():
            continue
        for ruta in _iterar_cs(raiz):
            if _ruta_excluida(ruta):
                continue
            if any(parte in DIRS_IGNORADOS for parte in ruta.parts):
                continue
            vistos += 1
            if vistos > limite_ficheros:
                return hallazgos
            hallazgos.extend(analizar_fichero(ruta, cat))
    return hallazgos


def _iterar_cs(raiz: Path) -> Iterator[Path]:
    for ruta in raiz.rglob("*.cs"):
        if ruta.is_file():
            yield ruta


def resumen(hallazgos: List[HallazgoCalidad]) -> dict:
    """Cuenta hallazgos por severidad y por regla."""
    por_severidad: dict = {}
    por_regla: dict = {}
    por_archivo: dict = {}
    for h in hallazgos:
        por_severidad[h.severidad] = por_severidad.get(h.severidad, 0) + 1
        por_regla[h.id] = por_regla.get(h.id, 0) + 1
        por_archivo[h.origen] = por_archivo.get(h.origen, 0) + 1
    return {
        "total": len(hallazgos),
        "por_severidad": por_severidad,
        "por_regla": por_regla,
        "por_archivo": dict(sorted(por_archivo.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


__all__ = [
    "analizar_fichero", "escanear_arbol", "resumen",
    "escanear_httpclient", "escanear_catch_vacio", "escanear_async_void",
    "escanear_tunel_fuera_motor", "DIRS_IGNORADOS", "LIMITE_BYTES",
]
