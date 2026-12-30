"""Motor de escaneo estatico preventivo de STM_QA.

Recorre el arbol fuente aplicando las reglas de convencion del catalogo. No es
un analizador de flujo: es un **guardián de convenciones** que delata, en el
arbol, los mismos antipatrones que la compilacion y los analizadores de Roslyn
senalan despues (``new HttpClient`` directo -> agotamiento de puertos, ``catch``
vacio sin marca -> errores silenciados, ``async void`` sin ``try`` -> excepcion
no capturada). Detectarlos pronto evita el parche tardio.

Cada regla declara sus ``extensiones`` en el catalogo, asi que el barrido no se
limita a ``.cs``: tambien cubre ``.gd``, ``.yml``, ``.json``, ``.md``... segun
lo que cada convencion necesite (por ejemplo, el gate de marcadores de conflicto
de merge). Es pura lectura: no modifica ni ejecuta nada.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Tuple

from .catalogo import Catalogo, get_catalogo
from .modelos import HallazgoCalidad, ResultadoEscaneo

#: Tamano maximo de fichero que se inspecciona.
LIMITE_BYTES = 1024 * 1024
#: Maximo de ficheros que un barrido recorre; por encima, el resultado es
#: incompleto y el gate no puede presentarlo como "sin conflictos".
LIMITE_FICHEROS = 20000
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
#: ``Actualizaciones`` guarda copias congeladas de releases antiguas: no se
#: escanean porque no son codigo vivo del visor.
_RUTAS_EXCLUIDAS: Tuple[str, ...] = ("/tests/", "/bin/", "/obj/", "/actualizaciones/", "STM_QA/csharp")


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
def escanear_patron(texto: str, origen: str, patron: "re.Pattern[str]", base: HallazgoCalidad) -> List[HallazgoCalidad]:
    """Regla generica por linea: delata cada linea que case con el patron.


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
    "QA-HTTPCLIENTE-DIRECTO": "patron",
    "QA-CATCH-VACIO": "catch",
    "QA-ASYNC-VOID": "asyncvoid",
    "QA-TUNEL-MOTOR-UNICO": "tunel",
}


def _aplicar_reglas(
    texto: str,
    origen: str,
    catalogo: Catalogo,
    solo_reglas: Optional[frozenset] = None,
) -> List[HallazgoCalidad]:
    hallazgos: List[HallazgoCalidad] = []
    for regla in catalogo.reglas:
        if solo_reglas is not None and regla.id not in solo_reglas:
            continue
        if Path(origen).suffix.lower() not in regla.extensiones:
            continue
        if Path(origen).name in regla.excluir:
            continue
        base = HallazgoCalidad(regla.id, regla.severidad, regla.descripcion, preventivo=regla.preventivo)
        clase = _IMPLEMENTACIONES.get(regla.id)
        if clase == "patron":
            patron = catalogo.patron_compilado(regla.id)
            if patron is not None:
                hallazgos.extend(escanear_patron(texto, origen, patron, base))
        elif clase == "catch":
            hallazgos.extend(escanear_catch_vacio(texto, origen, base))
        elif clase == "asyncvoid":
            hallazgos.extend(escanear_async_void(texto, origen, base))
        elif clase == "tunel":
            patron = catalogo.patron_compilado(regla.id)
            if patron is not None:
                hallazgos.extend(escanear_tunel_fuera_motor(texto, origen, patron, base))
    return hallazgos


def analizar_fichero(
    ruta: Path,
    catalogo: Optional[Catalogo] = None,
    solo_reglas: Optional[frozenset] = None,
) -> List[HallazgoCalidad]:
    """Analiza un unico fichero fuente con las reglas de convencion.

    Solo se aplican las reglas cuya ``extensiones`` incluye la del fichero.
    ``solo_reglas`` acota el barrido a un subconjunto de ids del catalogo (lo usa
    el gate de marcadores de CI, que no debe arrastrar la deuda de otras reglas).
    """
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
    return _aplicar_reglas(texto, str(ruta), cat, solo_reglas)


def _ruta_excluida(ruta: Path) -> bool:
    texto = str(ruta).replace("\\", "/").lower()
    return any(marca.lower() in texto for marca in _RUTAS_EXCLUIDAS)


def escanear_arbol(
    raices: Sequence[Path],
    catalogo: Optional[Catalogo] = None,
    limite_ficheros: int = LIMITE_FICHEROS,
    solo_reglas: Optional[frozenset] = None,
) -> ResultadoEscaneo:
    """Recorre uno o varios arboles y aplica las reglas de convencion.

    El barrido cubre todas las extensiones declaradas por las reglas del
    catalogo (no solo ``.cs``); cada regla se aplica despues a los ficheros de
    su extension. Devuelve un ``ResultadoEscaneo``: ademas de los hallazgos,
    expone el inventario recorrido y la marca ``incompleto`` cuando el arbol
    supera ``limite_ficheros`` y el barrido queda truncado.

    ``solo_reglas`` acota el barrido a un subconjunto de ids del catalogo: el
    gate de marcadores de CI lo usa para bloquear solo por marcadores reales sin
    arrastrar la deuda todavia abierta de otras reglas.
    """
    cat = catalogo or get_catalogo()
    extensiones = _extensiones_declaradas(cat, solo_reglas)
    resultado = ResultadoEscaneo(limite=limite_ficheros)
    for raiz in raices:
        raiz = Path(raiz)
        if raiz.is_file():
            resultado.hallazgos.extend(analizar_fichero(raiz, cat, solo_reglas))
            continue
        if not raiz.is_dir():
            continue
        for ruta in _iterar_fuentes(raiz, extensiones):
            if _ruta_excluida(ruta):
                continue
            if any(parte in DIRS_IGNORADOS for parte in ruta.parts):
                continue
            if resultado.inventario >= limite_ficheros:
                resultado.incompleto = True
                resultado.motivos.append(
                    f"inventario supera el limite de {limite_ficheros} ficheros; "
                    "el barrido queda truncado y no puede declararse 'sin conflictos'"
                )
                return resultado
            resultado.inventario += 1
            resultado.hallazgos.extend(analizar_fichero(ruta, cat, solo_reglas))
    return resultado


def _extensiones_declaradas(catalogo: Catalogo, solo_reglas: Optional[frozenset] = None) -> frozenset:
    """Extensiones que alguna regla del catalogo declara analizar.

    Con ``solo_reglas`` se consideran unicamente las reglas seleccionadas, de
    modo que el barrido no recorra extensiones que no va a inspeccionar.
    """
    reglas = [r for r in catalogo.reglas if solo_reglas is None or r.id in solo_reglas]
    extensiones = {ext for regla in reglas for ext in regla.extensiones}
    return frozenset(extensiones) or frozenset({".cs"})


def _iterar_fuentes(raiz: Path, extensiones: frozenset) -> Iterator[Path]:
    """Itera los ficheros de ``raiz`` cuya extension esta entre las declaradas."""
    for ruta in raiz.rglob("*"):
        if ruta.is_file() and ruta.suffix.lower() in extensiones:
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
