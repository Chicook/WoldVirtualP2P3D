"""
BLK7STM1 - Analizador de marcado SGML/HTML (declaraciones <!...>).

Objetivo original: copia de `_markupbase.ParserBase` de CPython. Es una
clase base para parsers SGML/HTML/XHTML. Lleva la cuenta de linea y posicion
en el texto y reconoce las declaraciones `<!...>`: comentarios, secciones
marcadas (`<![CDATA[...]]>` y variantes de MS Office), `<!DOCTYPE ...>` con
su subconjunto interno, `<!ELEMENT>`, `<!ATTLIST>`, `<!ENTITY>` y
`<!NOTATION>`.

Adaptacion al sistema:
  - Clase `AnalizadorMarcado`: clase nueva y autonoma con funciones
    unificadas. Recorre el texto en una sola pasada, devuelve la lista de
    eventos encontrados (tipo, datos, linea y desplazamiento) y conserva los
    ganchos `handle_decl`, `handle_comment` y `unknown_decl` para que una
    subclase cambie el comportamiento sin tocar el analisis.
  - Clases anidadas (subsistemas) dentro de `AnalizadorMarcado`:
      * `Posicion`: guarda linea y desplazamiento y los actualiza por tramos.
      * `Patrones`: guarda las expresiones regulares compiladas una sola vez.
        Evita recompilar en cada analisis.
      * `Resultado`: acumula los eventos y sus cuentas por tipo en una sola
        pasada (sin recorrer la lista otra vez para contar).
  - Bloque blockchain local con el panel de informacion y su hash SHA-256.

Se puede importar sin ejecutar nada: solo define clases y funciones.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 del bloque de informacion
import json  # imprime y ordena los datos del bloque
import re  # expresiones regulares de los patrones de marcado
import sys  # salida de pantalla y codificacion
import textwrap  # parte las lineas largas del panel
from datetime import datetime, timezone  # marca de tiempo del bloque
from pathlib import Path  # leer el fichero de la orden analizar
from typing import Any  # tipo generico

# ------------------------------------------------------------------ cache pyc
# Los .pyc del proyecto no se guardan en __pycache__ junto al codigo: se
# guardan en ConsTructorBKPRCN/CHPY mientras el programa se ejecuta y se
# borran al terminar (la carpeta queda vacia). Se consigue con
# sys.pycache_prefix, que le dice a Python donde escribir los .pyc.
import atexit as _atexit, shutil as _shutil, sys as _sys
from pathlib import Path as _Path

_BASE = _Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name == "stm1" else _BASE
_CHPY = _RAIZ / "ConsTructorBKPRCN" / "CHPY"
if not getattr(_sys, "_chpy_registrado", False):
    _sys.pycache_prefix = str(_CHPY)
    _CHPY.mkdir(parents=True, exist_ok=True)

    def _limpiar_chpy() -> None:
        """Borra el contenido de CHPY y los __pycache__ del proyecto."""
        for _hijo in list(_CHPY.iterdir()):
            if _hijo.is_dir():
                _shutil.rmtree(_hijo, ignore_errors=True)
            else:
                _hijo.unlink(missing_ok=True)
        for _sobrante in (_RAIZ / "__pycache__", _RAIZ / "stm1" / "__pycache__"):
            _shutil.rmtree(_sobrante, ignore_errors=True)

    _atexit.register(_limpiar_chpy)
    _sys._chpy_registrado = True


# ================================================================== clase principal
class AnalizadorMarcado:
    """Analizador de declaraciones SGML/HTML en un texto.

    Que hace:
      - `analizar(texto)`: recorre el texto, encuentra cada `<!...>` y
        devuelve la lista de eventos con su posicion.
      - `parse_declaration(i)`, `parse_comment(i)`, `parse_marked_section(i)`:
        el analisis de cada tipo de declaracion (mismos nombres y mismos
        valores de retorno que el original: indice siguiente o -1 si esta
        incompleta al final del texto).
      - `handle_decl(data)`, `handle_comment(data)`, `unknown_decl(data)`:
        ganchos que guardan el evento. Una subclase los puede sobrescribir.
      - `resumen()`: total y cuentas por tipo.
      - `info()`: panel de informacion con el bloque blockchain.

    Atributos:
      rawdata  : texto que se esta analizando (mismo nombre que el original).
      posicion : subsistema `Posicion` (linea y desplazamiento).
      registro : subsistema `Resultado` (eventos y cuentas).
    """

    # -------------------------------------------------------------- subsistema 1
    class Posicion:
        """Subsistema que lleva la cuenta de linea y desplazamiento.

        `avanzar(rawdata, i, j)` recorre el tramo [i, j) del texto una sola
        vez: cuenta los saltos de linea y calcula el desplazamiento dentro de
        la ultima linea. `actual()` devuelve la pareja (linea, desplazamiento).
        """

        def __init__(self) -> None:
            self.linea = 1
            self.desplazamiento = 0

        def reiniciar(self) -> None:
            """Vuelve al principio del texto: linea 1, desplazamiento 0."""
            self.linea = 1
            self.desplazamiento = 0

        def actual(self) -> tuple[int, int]:
            """Devuelve (linea, desplazamiento) actuales."""
            return self.linea, self.desplazamiento

        def avanzar(self, rawdata: str, i: int, j: int) -> int:
            """Actualiza la posicion al recorrer el tramo [i, j).

            Si el tramo tiene saltos de linea, cuenta cuantos hay y calcula
            el desplazamiento respecto al ultimo salto. Si no, suma la
            longitud del tramo al desplazamiento. Devuelve `j`.
            """
            if i >= j:
                return j
            nlineas = rawdata.count("\n", i, j)
            if nlineas:
                self.linea += nlineas
                ultimo = rawdata.rindex("\n", i, j)
                self.desplazamiento = j - (ultimo + 1)
            else:
                self.desplazamiento += j - i
            return j

    # -------------------------------------------------------------- subsistema 2
    class Patrones:
        """Subsistema de patrones: expresiones regulares compiladas una vez.

        Las fuentes se guardan en `FUENTES` y se compilan la primera vez que
        se piden. Asi todos los analisis comparten los mismos objetos regex
        y no se recompilan. `limpiar()` borra la cache.
        """

        FUENTES: dict[str, str] = {
            # Cierre de comentario HTML: -- seguido de espacios y >
            "comentario": r"--\s*>",
            # Cierre de seccion marcada normal: ]]>
            "seccion": r"]\s*]\s*>",
            # Cierre de seccion marcada de MS Office: ]>
            "seccion_ms": r"]\s*>",
            # Literal entre comillas simples o dobles, con espacios al final
            "cadena": r"('[^']*'|\"[^\"]*\")\s*",
            # Nombre de declaracion o etiqueta SGML: letra inicial y luego
            # letras, digitos, punto, guion o guion bajo; espacios finales
            "nombre": r"[a-zA-Z][-._a-zA-Z0-9]*\s*",
        }
        _cache: dict[str, Any] = {}

        @classmethod
        def obtener(cls, nombre: str) -> Any:
            """Devuelve el regex compilado `nombre`, compilandolo si hace falta."""
            if nombre not in cls._cache:
                cls._cache[nombre] = re.compile(cls.FUENTES[nombre])
            return cls._cache[nombre]

        @classmethod
        def limpiar(cls) -> None:
            """Borra los regex compilados (se recompilan al pedirlos)."""
            cls._cache.clear()

    # -------------------------------------------------------------- subsistema 3
    class Resultado:
        """Subsistema de resultados: guarda los eventos y sus cuentas.

        `agregar(evento)` añade el evento y suma 1 en su tipo en la misma
        llamada. `resumen()` da el total y las cuentas sin recorrer la lista.
        """

        def __init__(self) -> None:
            self.eventos: list[dict[str, Any]] = []
            self.cuentas: dict[str, int] = {}

        def agregar(self, evento: dict[str, Any]) -> None:
            """Añade un evento y actualiza las cuentas por tipo."""
            self.eventos.append(evento)
            tipo = evento.get("tipo", "desconocido")
            self.cuentas[tipo] = self.cuentas.get(tipo, 0) + 1

        def limpiar(self) -> None:
            """Vacia eventos y cuentas."""
            self.eventos.clear()
            self.cuentas.clear()

        def resumen(self) -> dict[str, Any]:
            """Devuelve el total de eventos y las cuentas por tipo."""
            return {"total": len(self.eventos), "por_tipo": dict(self.cuentas)}

    # -------------------------------------------------------------- construccion
    def __init__(self, texto: str = "") -> None:
        # Texto a analizar (mismo nombre que el original: rawdata).
        self.rawdata: str = texto
        # Variables que el original usaba para las declaraciones.
        self.lineno = 1
        self.offset = 0
        self._decl_otherchars = ""
        # Subsistemas anidados.
        self.posicion = self.Posicion()
        self.registro = self.Resultado()

    # -------------------------------------------------------------- posicion
    def reiniciar(self) -> None:
        """Reinicia la posicion y los eventos para un analisis nuevo."""
        self.posicion.reiniciar()
        self.lineno, self.offset = self.posicion.actual()
        self.registro.limpiar()

    def getpos(self) -> tuple[int, int]:
        """Devuelve (linea, desplazamiento) actuales."""
        return self.posicion.actual()

    def updatepos(self, i: int, j: int) -> int:
        """Actualiza la posicion al recorrer [i, j) del texto actual."""
        j = self.posicion.avanzar(self.rawdata, i, j)
        self.lineno, self.offset = self.posicion.actual()
        return j

    # -------------------------------------------------------------- analisis principal
    def analizar(self, texto: str | None = None) -> list[dict[str, Any]]:
        """Analiza `texto` (o el `rawdata` actual si es None).

        Busca cada `<!` y llama a `parse_declaration`. Si una declaracion
        queda incompleta (devuelve -1), se detiene y conserva lo ya
        encontrado. Devuelve la lista de eventos del registro.
        """
        if texto is not None:
            self.rawdata = texto
            self.reiniciar()
        elif not self.registro.eventos:
            self.reiniciar()
        raw = self.rawdata
        n = len(raw)
        i = 0
        while True:
            j = raw.find("<!", i)
            if j < 0:
                self.updatepos(i, n)
                break
            self.updatepos(i, j)
            fin = self.parse_declaration(j)
            if fin < 0:
                # Declaracion incompleta: se para y se guarda lo leido.
                self.updatepos(j, n)
                break
            self.updatepos(j, fin)
            i = fin
        return self.registro.eventos

    def resumen(self) -> dict[str, Any]:
        """Devuelve el resumen de los eventos del ultimo analisis."""
        return self.registro.resumen()

    # -------------------------------------------------------------- declaraciones
    def parse_declaration(self, i: int) -> int:
        """Analiza la declaracion que empieza en `i`, o -1 si esta incompleta.

        Decide el tipo: comentario `<!--`, seccion marcada `<![`, o
        declaracion con nombre (doctype, element, attlist, entity, notation).
        Para `doctype` guarda `handle_decl`; para el resto `unknown_decl`.
        """
        raw = self.rawdata
        j = i + 2
        if raw[i:j] != "<!":
            raise AssertionError("llamada inesperada a parse_declaration")
        if raw[j:j + 1] == ">":
            # Comentario vacio <!>
            return j + 1
        # Ojo: el tramo es de 2 caracteres. Un "-" solo se da cuando el
        # texto acaba en "-" (inicio de comentario cortado por el buffer);
        # "" es fin de texto. Con un solo caracter tambien cortaba "--".
        if raw[j:j + 2] in ("-", ""):
            # Inicio de comentario con limite de buffer, o fin del texto.
            return -1
        if raw[j:j + 2] == "--":
            return self.parse_comment(i)
        if raw[j:j + 1] == "[":
            return self.parse_marked_section(i)

        decltype, j = self._scan_name(j, i)
        if j < 0:
            return j
        if decltype == "doctype":
            self._decl_otherchars = ""
        fin = self._fin_declaracion(j)
        if fin < 0:
            return -1
        datos = raw[i + 2:fin - 1]
        if decltype == "doctype":
            self.handle_decl(datos)
        else:
            self.unknown_decl(datos)
        return fin

    def _fin_declaracion(self, j: int) -> int:
        """Busca el `>` que cierra la declaracion desde `j`.

        Salta los literales entre comillas y los subconjuntos entre `[` y `]`
        (los `>` dentro de un `<!DOCTYPE ... [ ... ]>` no cierran). Devuelve
        el indice siguiente al `>`, o -1 si el texto termina antes.
        """
        raw = self.rawdata
        n = len(raw)
        cadena = self.Patrones.obtener("cadena")
        profundidad = 0
        while j < n:
            c = raw[j]
            if c in "'\"":
                m = cadena.match(raw, j)
                if not m:
                    return -1
                j = m.end()
            elif c == "[":
                profundidad += 1
                j += 1
            elif c == "]":
                if profundidad > 0:
                    profundidad -= 1
                j += 1
            elif c == ">" and profundidad == 0:
                return j + 1
            else:
                j += 1
        return -1

    def parse_comment(self, i: int, report: int = 1) -> int:
        """Analiza un comentario `<!-- ... -->` desde `i`.

        Devuelve el indice siguiente al cierre, o -1 si no esta cerrado.
        Con `report` distinto de 0 llama a `handle_comment` con el contenido.
        """
        raw = self.rawdata
        if raw[i:i + 4] != "<!--":
            raise AssertionError("llamada inesperada a parse_comment")
        m = self.Patrones.obtener("comentario").search(raw, i + 4)
        if not m:
            return -1
        if report:
            self.handle_comment(raw[i + 4:m.start()])
        return m.end()

    def parse_marked_section(self, i: int, report: int = 1) -> int:
        """Analiza una seccion marcada `<![ ... ]]>` desde `i`.

        Acepta las palabras de estado normales (temp, cdata, ignore, include,
        rcdata) que cierran con `]]>`, y las de MS Office (if, else, endif)
        que cierran con `]>`. Devuelve el indice siguiente, o -1.
        """
        raw = self.rawdata
        if raw[i:i + 3] != "<![":
            raise AssertionError("llamada inesperada a parse_marked_section")
        nombre, j = self._scan_name(i + 3, i)
        if j < 0:
            return j
        if nombre in {"temp", "cdata", "ignore", "include", "rcdata"}:
            patron = self.Patrones.obtener("seccion")
        elif nombre in {"if", "else", "endif"}:
            patron = self.Patrones.obtener("seccion_ms")
        else:
            raise AssertionError(
                "palabra de estado desconocida %r en seccion marcada" % nombre
            )
        m = patron.search(raw, i + 3)
        if not m:
            return -1
        if report:
            self.unknown_decl(raw[i + 3:m.start()])
        return m.end()

    def _scan_name(self, i: int, declstartpos: int) -> tuple[str | None, int]:
        """Lee un nombre SGML en `i` y devuelve (nombre en minusculas, fin).

        Devuelve (None, -1) si el nombre llega justo al final del texto
        (incompleto). Si no hay nombre valido, lo anota en el registro como
        error y devuelve (None, -1).
        """
        raw = self.rawdata
        n = len(raw)
        if i == n:
            return None, -1
        m = self.Patrones.obtener("nombre").match(raw, i)
        if m:
            s = m.group()
            nombre = s.strip()
            if (i + len(s)) == n:
                return None, -1  # nombre al final: incompleto
            return nombre.lower(), m.end()
        # Error de sintaxis: se registra para no romper el analisis completo.
        linea, desplazamiento = self.getpos()
        self.registro.agregar({
            "tipo": "error",
            "datos": raw[declstartpos:declstartpos + 20],
            "linea": linea,
            "offset": desplazamiento,
        })
        return None, -1

    # -------------------------------------------------------------- ganchos
    def _agregar_evento(self, tipo: str, datos: str) -> None:
        """Guarda un evento con la posicion actual en el subsistema Resultado."""
        linea, desplazamiento = self.getpos()
        self.registro.agregar({
            "tipo": tipo,
            "datos": datos,
            "linea": linea,
            "offset": desplazamiento,
        })

    def handle_decl(self, data: str) -> None:
        """Gancho para una declaracion `<!DOCTYPE ...>` (se puede sobrescribir)."""
        self._agregar_evento("doctype", data)

    def handle_comment(self, data: str) -> None:
        """Gancho para un comentario `<!-- ... -->` (se puede sobrescribir)."""
        self._agregar_evento("comentario", data)

    def unknown_decl(self, data: str) -> None:
        """Gancho para el resto de declaraciones y secciones marcadas.

        El original no hacia nada ahi. Aqui guarda el evento como
        `declaracion` para que el resumen muestre todo lo encontrado.
        """
        self._agregar_evento("declaracion", data)

    # -------------------------------------------------------------- informacion
    def info(self) -> dict[str, Any]:
        """Crea el bloque de informacion y devuelve el panel y la cadena."""
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        return {
            "panel": crear_panel(lineas),
            "cadena": [b.como_diccionario() for b in cadena.bloques],
            "valida": cadena.es_valida(),
        }


# ------------------------------------------------------------------ extensiones
# [NUEVO - COMENTADO POR EL MOMENTO]
# Alias para codigo que esperaba la clase original de `_markupbase`. Si se
# necesita, descomenta esta linea:
#
# ParserBase = AnalizadorMarcado


# [NUEVO - COMENTADO POR EL MOMENTO]
# Ejemplo de subclase que usa los ganchos: guarda solo comentarios y cuenta
# las declaraciones DOCTYPE sin guardar su texto.
#
# class AnalizadorComentarios(AnalizadorMarcado):
#     """Subclase de ejemplo: solo guarda comentarios y cuenta doctypes."""
#     def __init__(self, texto: str = ""):
#         super().__init__(texto)
#         self.doctypes = 0
#     def handle_decl(self, data: str) -> None:
#         self.doctypes += 1
#     def unknown_decl(self, data: str) -> None:
#         pass  # ignora el resto de declaraciones


# [NUEVO - COMENTADO POR EL MOMENTO]
# Subrutina sugerida para leer un fichero de marcado y analizarlo de una vez:
#
# def analizar_fichero(ruta: str) -> list[dict]:
#     """Lee el fichero `ruta` (UTF-8 con reemplazo) y devuelve sus eventos."""
#     texto = Path(ruta).read_text(encoding="utf-8", errors="replace")
#     return AnalizadorMarcado().analizar(texto)


# ================================================================== blockchain
# Minima arquitectura tipo blockchain local para este modulo.
#
# Que construye:
#   - `Bloque`: indice, marca de tiempo, datos, hash del bloque anterior y
#     su propio hash SHA-256.
#   - `CadenaBloques`: bloque genesis + bloques enlazados por hash, con
#     `es_valida()` para detectar alteraciones.
#   - `crear_panel()`: dibuja el panel de texto en la terminal.
#   - `cadena_de_informacion()`: cadena con el bloque que describe el modulo.

HASH_GENESIS = "0" * 64


class Bloque:
    """Un bloque de la cadena con su huella SHA-256."""

    def __init__(
        self,
        indice: int,
        datos: Any,
        hash_previo: str = HASH_GENESIS,
        marca_tiempo: str | None = None,
    ) -> None:
        self.indice = indice
        self.datos = datos
        self.hash_previo = hash_previo
        # Si no se pasa marca de tiempo se usa la hora actual en UTC.
        self.marca_tiempo = marca_tiempo or datetime.now(timezone.utc).isoformat()
        self.hash = self.calcular_hash()

    def calcular_hash(self) -> str:
        """Devuelve el SHA-256 (hexadecimal) del contenido del bloque."""
        contenido = json.dumps(
            {
                "indice": self.indice,
                "marca_tiempo": self.marca_tiempo,
                "datos": self.datos,
                "hash_previo": self.hash_previo,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def como_diccionario(self) -> dict[str, Any]:
        """Devuelve el bloque como diccionario."""
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "datos": self.datos,
            "hash_previo": self.hash_previo,
            "hash": self.hash,
        }


class CadenaBloques:
    """Cadena de bloques enlazados por hash."""

    def __init__(self) -> None:
        self.bloques: list[Bloque] = [
            Bloque(0, {"tipo": "genesis", "modulo": "BLK7STM1"}, HASH_GENESIS)
        ]

    def ultimo(self) -> Bloque:
        """Devuelve el ultimo bloque de la cadena."""
        return self.bloques[-1]

    def agregar_bloque(self, datos: Any) -> Bloque:
        """Crea un bloque con `datos`, lo enlaza al anterior y lo añade."""
        anterior = self.ultimo()
        bloque = Bloque(len(self.bloques), datos, anterior.hash)
        self.bloques.append(bloque)
        return bloque

    def es_valida(self) -> bool:
        """Devuelve True si la cadena no fue alterada."""
        for posicion, bloque in enumerate(self.bloques):
            if bloque.calcular_hash() != bloque.hash:
                return False
            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:
                return False
        return True


TEXTO_INFO = [
    "BLK7STM1 - ANALIZADOR DE MARCADO SGML/HTML",
    "",
    "QUE HACE:",
    "  Detecta declaraciones <!...> en un texto: comentarios, secciones",
    "  marcadas (CDATA y variantes de MS Office), DOCTYPE con subconjunto",
    "  interno, ELEMENT, ATTLIST, ENTITY y NOTATION. Devuelve eventos con",
    "  tipo, datos, linea y desplazamiento. Clases anidadas: Posicion,",
    "  Patrones (regex en cache) y Resultado (eventos y cuentas).",
    "",
    "COMO SE USA:",
    "  terminal:   python stm1/BLK7STM1.py analizar --texto \"<!-- hola -->\"",
    "              python stm1/BLK7STM1.py analizar --fichero pagina.html",
    "              python stm1/BLK7STM1.py info",
    "  en codigo:  from stm1.BLK7STM1 import AnalizadorMarcado",
    "              a = AnalizadorMarcado()",
    "              eventos = a.analizar(texto)",
    "              a.resumen()   -> total y cuentas por tipo",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques local.",
    "  Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_panel(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un panel de texto con bordes ASCII para la terminal."""
    interior = ancho - 4
    envueltas: list[str] = []
    for linea in lineas:
        if not linea:
            envueltas.append("")
        else:
            envueltas.extend(textwrap.wrap(linea, width=interior) or [""])
    borde = "+" + "-" * (ancho - 2) + "+"
    filas = [borde]
    for linea in envueltas:
        filas.append("| " + linea.ljust(interior) + " |")
    filas.append(borde)
    return "\n".join(filas)


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo."""
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK7STM1",
            "descripcion": "Analizador de declaraciones SGML/HTML con clases anidadas Posicion, Patrones y Resultado.",
            "uso": "AnalizadorMarcado().analizar(texto) | python stm1/BLK7STM1.py analizar|info",
        }
    )
    return cadena


# ------------------------------------------------------------------ linea de ordenes
def configurar_salida() -> None:
    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes: analizar e info."""
    parser = argparse.ArgumentParser(
        prog="BLK7STM1",
        description="Analizador de marcado SGML/HTML (declaraciones <!...>).",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("analizar", help="analiza un texto o un fichero de marcado")
    p.add_argument("--texto", default="", help="texto a analizar")
    p.add_argument("--fichero", default="", help="fichero a leer y analizar")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="analizar")

    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(orden="info")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        print(AnalizadorMarcado().info()["panel"])
        return 0
    args = parser.parse_args(argumentos)
    if args.orden == "info":
        datos = AnalizadorMarcado().info()
        print(json.dumps(datos, indent=2, ensure_ascii=False) if args.json else datos["panel"])
        return 0
    texto = args.texto
    if args.fichero:
        try:
            texto = Path(args.fichero).read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            print(f"No se pudo leer {args.fichero}: {err}", file=sys.stderr)
            return 2
    analizador = AnalizadorMarcado()
    eventos = analizador.analizar(texto)
    if args.json:
        print(json.dumps({"resumen": analizador.resumen(), "eventos": eventos},
                         indent=2, ensure_ascii=False))
    else:
        for evento in eventos:
            print(f"{evento['linea']}:{evento['offset']}  {evento['tipo']:<12}  {evento['datos']}")
        resumen = analizador.resumen()
        print(f"\n{resumen['total']} eventos | por tipo: {resumen['por_tipo']}")
    return 0


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())