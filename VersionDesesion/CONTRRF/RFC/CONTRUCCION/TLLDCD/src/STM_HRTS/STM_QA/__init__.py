"""STM_QA — subsistema de calidad preventiva del taller WoldVirtualP2P3D.

A diferencia de STM_DEF (que persigue el dropper "EtherHiding" ya presente),
STM_QA **se adelanta** a los errores y advertencias antes de que lleguen a
compilar o a revisarse a mano. Unifica dos entradas:

  1. **catalogo.json** — fuente unica de verdad: los codigos de diagnostico de
     Roslyn (CS*, CA*, IDE*) observados en el visor y las reglas de convencion
     propias del proyecto (``new HttpClient``, ``catch`` vacio, ``async void``).
     Lo consumen tanto la implementacion Python como la C#.

  2. **Diagnosticos vivos** — el volcado JSON que exporta la extension C# de
     VS Code (``resource``, ``code``, ``severity``, ``startLineNumber``...). Se
     normaliza a un informe homogeneo y se contrasta con el catalogo para saber
     *que hacer* (campo ``preventivo``) en lugar de parchear el sintoma.

Capacidades:

  * ``escanear``    — barrido estatico del codigo C# con las reglas de convencion.
  * ``ingesta``     — normalizacion de un volcado de diagnosticos.
  * ``puerta``      — paso bloqueante de CI: falla si hay regresiones.
  * ``catalogo``    — consulta de codigos y reglas (con su guia preventiva).

El paquete vive en ``STM_HRTS/STM_QA`` y reutiliza el registro canonico de rutas
(``STM_HRTS/utils/add_utils/rutas.py``) para no recomponer rutas a mano.
"""
from __future__ import annotations

import sys
from pathlib import Path

#: Marca que identifica la raiz ``src/`` subiendo directorios.
MARCA_RAIZ: tuple[str, ...] = ("STM_HRTS", "utils", "add_utils")


def anclar_src() -> Path:
    """Devuelve la raiz ``src/`` y la deja disponible en ``sys.path``.

    Permite que el paquete funcione igual ejecutado suelto, con ``-m`` o
    importado desde otro sitio, sin depender de imports relativos rotos.
    """
    raiz: Path | None = None
    for padre in Path(__file__).resolve().parents:
        if padre.joinpath(*MARCA_RAIZ).is_dir():
            raiz = padre
            break
    if raiz is None:
        # Respaldo: STM_QA -> STM_HRTS -> src
        raiz = Path(__file__).resolve().parents[1]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    return raiz


#: Raiz ``src/`` del taller (donde viven STM_HRTS, VSC#, MTBGT...).
SRC_DIR: Path = anclar_src()
#: Directorio de este subsistema.
STM_QA_DIR: Path = Path(__file__).resolve().parent
#: Catalogo unico compartido por la implementacion Python y la C#.
CATALOGO_PATH: Path = STM_QA_DIR / "catalogo.json"
#: Directorio de la implementacion C# del subsistema.
CSHARP_DIR: Path = STM_QA_DIR / "csharp"

__all__ = [
    "SRC_DIR", "STM_QA_DIR", "CATALOGO_PATH", "CSHARP_DIR",
    "anclar_src", "MARCA_RAIZ",
]
