"""Entrada del manifiesto: ``hrts = STM_HRTS.__main__:main``.

``python -m STM_HRTS`` y el script ``hrts`` delegan en la consola de
``STM_PY`` (rutas, verificar, herramientas, ejecutar). Sin argumentos
muestra la ayuda y no abre el escudo.
"""
from __future__ import annotations

from STM_HRTS.STM_PY.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
