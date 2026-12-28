"""
BLK2STM3 - Generador de la comparacion visual "antes / despues" de LucIA 3D.

Que hace:
  - Toma pares de imagenes (antes, despues) y arma una lamina PNG con una
    fila por caso: titulo, etiqueta ANTES/DESPUES y pie de foto en dos lineas.
  - Todo lo que construye se escribe en ctrmd durante la ejecucion y se borra
    al cerrar (atexit + cierre explicito). ctrmd no conserva basura.

Estructura:
  - `GeneradorComparacion`: clase principal con funciones especificas:
    fuente, cargar_imagen, escalar, preparar_celdas, partir_texto,
    dibujar_cabecera, dibujar_fila, renderizar, ejecutar, cerrar y
    bloque_terminal.
  - `GeneradorComparacion.CacheFuentes`: clase anidada con la subrutina
    `obtener()`, que reutiliza ImageFont por tamano en vez de recargar el TTF.

Se puede importar sin ejecutar nada. Uso: python stm3/BLK2STM3.py
"""

# Pillow (PIL) esta instalado en el Python del proyecto; pyright no lo ve.
# pyright: reportMissingImports=false

from __future__ import annotations

import atexit  # borrado del PNG temporal al cerrar
import os  # lectura del archivo temporal y rutas de fuentes
from pathlib import Path  # rutas de imagenes y salida
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont  # composicion de la lamina PNG

# ------------------------------------------------------------------ constantes
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent
_TLLDCD_SRC = next(
    (c for c in (
        _STMPY_DIR.parents[1] / "TLLDCD" / "src",  # layout anterior
        _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
    ) if c.is_dir()),
    _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
)
CTRMD_DIR: Path = (
    _STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"
)
BASE_DEFECTO: Path = (
    _TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D"
    / "lucia3D" / "_pruebas"
)
SALIDA_DEFECTO: Path = CTRMD_DIR / "comparacion.png"
FUENTES = (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf")

ANCHO_CELDA = 430
MARGEN = 18
ALTO_TITULO = 64
ALTO_PIE = 58
ALTO_ETIQUETA = 26
TITULO = "LucIA 3D · antes / después del rigging con esqueleto Mixamo"
COLOR_FONDO = (18, 20, 26)
COLOR_TITULO = (235, 238, 245)
COLOR_ANTES = (255, 130, 120)
COLOR_DESPUES = (130, 235, 160)
COLOR_PIE = (170, 175, 190)

FILAS = (
    ("Reposo / IDLE", "Hombros inflados y axila rota (pesos por radio)",
     "Brazos y chaqueta deforman de forma natural (skin Mixamo)"),
    ("Gesto al hablar", "Manga clavada al torso: el brazo no sigue",
     "El brazo y el codo acompañan el gesto"),
    ("Cabeza girada 0,35 rad", "El cuello y el cuello de la chaqueta se estiran",
     "La cabeza gira sin arrastrar el torso"),
    ("Boca abierta (lipsync)", "Hueco blanco: la boca no tiene interior",
     "Óvalo oscuro anclado al morro real"),
)
IMAGENES = (
    ("antes/02_idle_reposo.png", "despues/01_reposo_t0.png"),
    ("antes/04_gesto_t11.png", "despues/03_hablando_t1.png"),
    ("antes/08_cabeza_giro.png", "despues/10_cabeza_giro.png"),
    ("rig/08_retrato_boca.png", "despues/05_boca_abierta.png"),
)

__all__ = [
    "CTRMD_DIR",
    "BASE_DEFECTO",
    "SALIDA_DEFECTO",
    "FILAS",
    "IMAGENES",
    "GeneradorComparacion",
    "main",
]


# ================================================================== clase principal
class GeneradorComparacion:
    """Construye la lamina comparativa y limpia su salida al cerrar."""

    class CacheFuentes:
        """Reutiliza ImageFont por tamano para no recargar el TTF."""

        def __init__(self) -> None:
            self._valores: dict[Any, Any] = {}
            self.aciertos: int = 0
            self.fallos: int = 0

        def obtener(self, clave: Any, funcion: Callable[[], Any]) -> Any:
            if clave in self._valores:
                self.aciertos += 1
                return self._valores[clave]
            self.fallos += 1
            valor = funcion()
            self._valores[clave] = valor
            return valor

    def __init__(
        self,
        base: Path | str | None = None,
        filas: tuple[tuple[str, str, str], ...] = FILAS,
        imagenes: tuple[tuple[str, str], ...] = IMAGENES,
        salida: Path | str | None = None,
        ancho_celda: int = ANCHO_CELDA,
        usar_cache: bool = True,
    ) -> None:
        self.BASE = Path(base) if base is not None else BASE_DEFECTO
        self.filas = filas
        self.imagenes = imagenes
        self.SALIDA = Path(salida) if salida is not None else SALIDA_DEFECTO
        self.ANCHO_CELDA = ancho_celda
        self.usar_cache = usar_cache
        self.cache = self.CacheFuentes()
        self._cerrado = False
        self._registrado = False

    # -------------------------------------------------------------- recursos
    def fuente(self, tam: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        """Devuelve la fuente del tamano pedido usando la cache."""
        def _cargar() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
            for ruta in FUENTES:
                if os.path.exists(ruta):
                    return ImageFont.truetype(ruta, tam)
            return ImageFont.load_default()

        if self.usar_cache:
            return self.cache.obtener(tam, _cargar)
        return _cargar()

    def cargar_imagen(self, ruta: Path | str) -> Image.Image:
        """Abre una imagen y la convierte a RGB cerrando el archivo origen."""
        with Image.open(self.BASE / ruta) as origen:
            return origen.convert("RGB")

    def escalar(self, imagen: Image.Image) -> Image.Image:
        """Escala la imagen al ancho de celda conservando la proporcion."""
        alto = int(imagen.height * self.ANCHO_CELDA / imagen.width)
        return imagen.resize((self.ANCHO_CELDA, alto), Image.Resampling.LANCZOS)

    def preparar_celdas(self) -> list[list[Image.Image]]:
        """Carga y escala cada par (antes, despues) una sola vez."""
        celdas: list[list[Image.Image]] = []
        for antes, despues in self.imagenes:
            celdas.append([self.escalar(self.cargar_imagen(r)) for r in (antes, despues)])
        if not celdas:
            raise ValueError("No hay imagenes para comparar")
        return celdas

    # -------------------------------------------------------------- dibujo
    def partir_texto(self, texto: str, ancho_max: float, dibujo: ImageDraw.ImageDraw,
                     fuente: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> list[str]:
        """Parte el pie de foto en lineas que quepan en el ancho de celda."""
        lineas: list[str] = []
        actual = ""
        for palabra in texto.split():
            prueba = f"{actual} {palabra}".strip()
            if actual and dibujo.textlength(prueba, font=fuente) > ancho_max:
                lineas.append(actual)
                actual = palabra
            else:
                actual = prueba
        lineas.append(actual)
        return lineas

    def dibujar_cabecera(self, dibujo: ImageDraw.ImageDraw) -> None:
        """Pinta el titulo general de la lamina."""
        dibujo.text((MARGEN, 16), TITULO, font=self.fuente(26), fill=COLOR_TITULO)

    def dibujar_fila(self, lienzo: Image.Image, dibujo: ImageDraw.ImageDraw,
                     y: int, fila: tuple[str, str, str], par: list[Image.Image],
                     alto_celda: int, f_etiqueta, f_pie) -> None:
        """Dibuja una fila completa: dos imagenes, etiquetas y pies de foto."""
        titulo, texto_antes, texto_despues = fila
        for col, (img, texto) in enumerate(zip(par, (texto_antes, texto_despues))):
            x = MARGEN + col * (self.ANCHO_CELDA + MARGEN)
            lienzo.paste(img, (x, y))
            color = COLOR_ANTES if col == 0 else COLOR_DESPUES
            etiqueta = "ANTES" if col == 0 else "DESPUÉS"
            dibujo.rectangle([x, y, x + self.ANCHO_CELDA, y + ALTO_ETIQUETA], fill=(0, 0, 0))
            dibujo.text((x + 8, y + 4), f"{etiqueta} · {titulo}", font=f_etiqueta, fill=color)
            lineas = self.partir_texto(texto, self.ANCHO_CELDA - 12, dibujo, f_pie)
            for i, linea in enumerate(lineas[:2]):
                dibujo.text((x + 6, y + alto_celda + 4 + i * 18), linea,
                            font=f_pie, fill=COLOR_PIE)

    def renderizar(self) -> tuple[Image.Image, int]:
        """Construye la lamina completa y devuelve (imagen, alto_celda)."""
        celdas = self.preparar_celdas()
        alto_celda = celdas[0][0].height
        ancho_total = MARGEN * 3 + self.ANCHO_CELDA * 2
        alto_total = ALTO_TITULO + len(celdas) * (alto_celda + ALTO_PIE + MARGEN) + MARGEN
        lienzo = Image.new("RGB", (ancho_total, alto_total), COLOR_FONDO)
        dibujo = ImageDraw.Draw(lienzo)
        f_etiqueta = self.fuente(17)
        f_pie = self.fuente(14)
        self.dibujar_cabecera(dibujo)
        y = ALTO_TITULO
        for fila, par in zip(self.filas, celdas):
            self.dibujar_fila(lienzo, dibujo, y, fila, par, alto_celda, f_etiqueta, f_pie)
            y += alto_celda + ALTO_PIE + MARGEN
        return lienzo, alto_celda

    # -------------------------------------------------------------- ejecucion
    def ejecutar(self) -> dict[str, Any]:
        """Genera el PNG en ctrmd y devuelve un resumen; se borra al cerrar."""
        if not self._registrado:
            atexit.register(self.cerrar)
            self._registrado = True
        self.SALIDA.parent.mkdir(parents=True, exist_ok=True)
        lienzo, alto_celda = self.renderizar()
        lienzo.save(self.SALIDA)
        resultado = {
            "salida": str(self.SALIDA),
            "tamano": lienzo.size,
            "filas": len(self.filas),
            "celdas": len(self.imagenes) * 2,
            "alto_celda": alto_celda,
            "ancho_celda": self.ANCHO_CELDA,
            "bytes": self.SALIDA.stat().st_size,
            "fuentes_cache": (self.cache.aciertos, self.cache.fallos),
        }
        lienzo.close()
        return resultado

    def cerrar(self) -> None:
        """Borra la salida generada en ctrmd (idempotente)."""
        if self._cerrado:
            return
        self._cerrado = True
        self.SALIDA.unlink(missing_ok=True)

    def bloque_terminal(self, resultado: dict[str, Any]) -> None:
        """Muestra un bloque corto con lo que hace y lo que genero."""
        ancho, alto = resultado["tamano"]
        aciertos, fallos = resultado["fuentes_cache"]
        lineas = (
            "BLK2STM3 · comparacion visual antes/despues (LucIA 3D rigging)",
            f"Que hace: une {resultado['filas']} casos ({resultado['celdas']} imagenes) "
            "en una lamina PNG con etiquetas y pies de foto.",
            f"Salida temporal: {resultado['salida']}",
            f"Lamina: {ancho}x{alto} px | celda {resultado['ancho_celda']}x"
            f"{resultado['alto_celda']} px | {resultado['bytes']} bytes",
            f"Cache de fuentes: {aciertos} aciertos / {fallos} cargas | "
            "el PNG se borra al cerrar.",
        )
        borde = "=" * 72
        print(borde)
        for linea in lineas:
            print(linea)
        print(borde)


# ================================================================== funciones de modulo
def main(base: Path | str | None = None) -> dict[str, Any]:
    """Punto de entrada: genera, informa y limpia la salida temporal."""
    generador = GeneradorComparacion(base=base)
    try:
        resultado = generador.ejecutar()
        generador.bloque_terminal(resultado)
        return resultado
    finally:
        generador.cerrar()


if __name__ == "__main__":
    main()
