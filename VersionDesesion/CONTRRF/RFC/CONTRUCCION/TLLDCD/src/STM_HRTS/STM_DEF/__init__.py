"""STM_DEF — subsistema defensivo del taller WoldVirtualP2P3D.

Hace exactamente lo contrario que el dropper "EtherHiding" hallado en la zona
``PRY`` (evidencia: ``actualizacion_aeef1149`` y ``actualizacion_cae205a3``).
Aquel loader:

  1. consultaba ``api.ethplorer.io`` para localizar una transaccion de su
     cartera C2,
  2. recuperaba el campo ``input`` de la transaccion por JSON-RPC
     (``ethereum.publicnode.com``),
  3. lo decodificaba de hex a JavaScript,
  4. lo ejecutaba con ``node`` en un fichero temporal,
  5. todo en silencio y sin dejar rastro.

STM_DEF invierte cada paso:

  1. **bloquea** los canales C2 (sinkhole DNS en ``hosts`` + reglas de
     firewall de salida) para que el payload no se pueda descargar;
  2. **vigila** las conexiones salientes reales y avisa de cualquier intento;
  3. **detecta** estaticamente el patron del dropper antes de que se ejecute;
  4. **sella** la integridad del arbol para delatar modificaciones silenciosas;
  5. **conserva** la evidencia (nunca borra) y falla de forma visible.

El paquete vive en ``STM_HRTS/STM_DEF`` y reutiliza el registro canonico de
rutas (``STM_HRTS/utils/add_utils/rutas.py``) para no rellenar rutas a mano.
"""
from __future__ import annotations

import sys
from pathlib import Path

#: Marca que identifica la raiz ``src/`` subiendo directorios, por prioridad.
#: Adaptativo: si la primera no esta, se prueban las siguientes en lugar de
#: caer en silencio a un padre equivocado.
MARCAS_RAIZ: tuple[tuple[str, ...], ...] = (
    ("STM_HRTS", "utils", "add_utils"),
    ("STM_HRTS", "VSC#"),
    ("VERSION.json", "VSC#"),
)
#: Marca clasica, mantenida por compatibilidad.
MARCA_RAIZ: tuple[str, ...] = MARCAS_RAIZ[0]


def _marca_encaja(padre: Path, marca: tuple[str, ...]) -> bool:
    """True si la marca identifica la raiz.

    Un solo camino: ``padre/a/b/c`` anidado (el clasico). Si esa ruta anidada
    no existe, se exige que todos los nombres sean hijos directos (para marcas
    de hermanos tipo ``VERSION.json`` + ``VSC#``).
    """
    if padre.joinpath(*marca).exists():
        return True
    return all((padre / parte).exists() for parte in marca)


def anclar_src() -> Path:
    """Devuelve la raiz ``src/`` y la deja disponible en ``sys.path``.

    Permite que el paquete funcione igual ejecutado suelto, con ``-m`` o
    importado desde otro sitio, sin depender de imports relativos rotos.
    Adaptativo: prueba varias marcas y anuncia cual uso; si ninguna casa,
    falla de forma visible (nunca un fallback silencioso a ``parents[1]``).
    """
    raiz: Path | None = None
    usada = ""
    for padre in Path(__file__).resolve().parents:
        for marca in MARCAS_RAIZ:
            if _marca_encaja(padre, marca):
                raiz = padre
                usada = "/".join(marca)
                break
        if raiz is not None:
            break
    if raiz is None:
        raise RuntimeError(
            "STM_DEF no encontro la raiz src/: ninguna marca encaja "
            f"({', '.join('/'.join(m) for m in MARCAS_RAIZ)}). "
            "No se ancla a un padre arbitrario."
        )
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    print(f"[STM_DEF] raiz src anclada por marca '{usada}': {raiz}", file=sys.stderr)
    return raiz


#: Raiz ``src/`` del taller (donde vive STM_HRTS, VSC#, MTBGT...).
SRC_DIR: Path = anclar_src()
#: Directorio de este subsistema.
STM_DEF_DIR: Path = Path(__file__).resolve().parent
#: Directorio de estado persistente (clave, sello, politica de blindaje).
ESTADO_DIR: Path = STM_DEF_DIR / "estado"


def retirar_cargador() -> list:
    """Quita el cargador remoto si reaparece, solo bajo peticion explicita.

    Ya no se ejecuta al importar: truncar ficheros durante el import es un
    patron que los antivirus confunden con un wiper. Se invoca desde la
    consola (`python -m STM_HRTS.STM_DEF retirar-cargador`).
    """
    try:
        from .eliminar import eliminar_cargador
    except Exception:
        return []
    try:
        return eliminar_cargador(STM_DEF_DIR)
    except OSError:
        return []


__all__ = [
    "SRC_DIR", "STM_DEF_DIR", "ESTADO_DIR", "anclar_src", "MARCA_RAIZ",
    "MARCAS_RAIZ", "retirar_cargador",
]
