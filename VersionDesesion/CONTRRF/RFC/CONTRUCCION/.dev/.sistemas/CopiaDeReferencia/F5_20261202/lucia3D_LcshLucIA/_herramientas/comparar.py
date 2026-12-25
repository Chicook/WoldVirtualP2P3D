import os

BASE = r"C:\Users\User\Desktop\LcshLucIA\_pruebas"
filas = [
    ("Reposo / IDLE", "Hombros inflados y axila rota (pesos por radio)",
     "Brazos y chaqueta deforman de forma natural (skin Mixamo)"),
    ("Gesto al hablar", "Manga clavada al torso: el brazo no sigue",
     "El brazo y el codo acompañan el gesto"),
    ("Cabeza girada 0,35 rad", "El cuello y el cuello de la chaqueta se estiran",
     "La cabeza gira sin arrastrar el torso"),
    ("Boca abierta (lipsync)", "Hueco blanco: la boca no tiene interior",
     "Óvalo oscuro anclado al morro real"),
]
imagenes = [
    ("antes/02_idle_reposo.png", "despues/01_reposo_t0.png"),
    ("antes/04_gesto_t11.png", "despues/03_hablando_t1.png"),
    ("antes/08_cabeza_giro.png", "despues/10_cabeza_giro.png"),
    ("rig/08_retrato_boca.png", "despues/05_boca_abierta.png"),
]

ANCHO_CELDA = 430
MARGEN = 18
ALTO_TITULO = 64
ALTO_PIE = 58

# El trabajo lo hace el modulo STM stm3/BLK2STM3.py (clase GeneradorComparacion).
import importlib.util as _importlib_util
import sys as _sys
from pathlib import Path as _Path

_RUTA_BLK2STM3 = (
    _Path(__file__).resolve().parents[7]
    / "CelebroLC" / "STMPY" / "stm3" / "BLK2STM3.py"
)
_clave = "_stm_blk2stm3"
if _clave in _sys.modules:
    _blk2 = _sys.modules[_clave]
else:
    _spec = _importlib_util.spec_from_file_location(_clave, _RUTA_BLK2STM3)
    if _spec is None or _spec.loader is None:
        raise ImportError(f"No se puede cargar el modulo STM: {_RUTA_BLK2STM3}")
    _blk2 = _importlib_util.module_from_spec(_spec)
    _sys.modules[_clave] = _blk2
    _spec.loader.exec_module(_blk2)

salida = os.path.join(BASE, "comparacion.png")
_generador = _blk2.GeneradorComparacion(
    base=BASE, filas=tuple(filas), imagenes=tuple(imagenes),
    salida=salida, ancho_celda=ANCHO_CELDA,
)
_lienzo, _ = _generador.renderizar()
_tamano = _lienzo.size
try:
    _lienzo.save(salida)
finally:
    _lienzo.close()
print("guardado", salida, _tamano)