"""Elimina el cargador remoto que Defender nombra PolinRider.

La muestra no se copia ni se ejecuta. Si un fichero de camuflaje
(``session.py`` o ``transport.py``) tiene el SHA-256 ya documentado del
incidente, se vacia en el sitio: un import residual no hace nada y el
contenido danino deja de estar en disco.
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List

#: SHA-256 del cargador EtherHiding (auditoria R-01, 1585 bytes).
HASH_CARGADOR = "45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a"
#: Nombres con los que se ha camuflado dentro del visor y de STM_DEF.
NOMBRES_CAMUFLAJE = frozenset({"session.py", "transport.py"})
#: Por encima de esto no es la muestra conocida; no se lee.
TOPE_BYTES = 64 * 1024


def _sha256(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as flujo:
        for bloque in iter(lambda: flujo.read(65536), b""):
            digest.update(bloque)
    return digest.hexdigest()


def _vaciar(ruta: Path) -> None:
    """Sustituye el contenido por un fichero vacio, sin dejar la muestra."""
    with ruta.open("r+b") as flujo:
        flujo.truncate(0)
    if ruta.stat().st_size != 0:
        ruta.write_bytes(b"")


def _anotar(base: Path, ruta: Path) -> None:
    registro = base / "estado"
    registro.mkdir(parents=True, exist_ok=True)
    linea = f"{datetime.now().isoformat(timespec='seconds')}  vaciado  {HASH_CARGADOR}  {ruta}\n"
    with (registro / "eliminaciones.log").open("a", encoding="utf-8") as flujo:
        flujo.write(linea)


def eliminar_cargador(raiz: Path) -> List[Dict[str, str]]:
    """Vacia cada copia del cargador conocido bajo ``raiz``.

    Solo toca ficheros cuyo nombre es de camuflaje y cuyo SHA-256 coincide
    con la muestra documentada. Devuelve la lista de rutas vaciadas.
    """
    raiz = Path(raiz)
    if not raiz.exists():
        return []
    vaciados: List[Dict[str, str]] = []
    candidatos = [raiz] if raiz.is_file() else list(raiz.rglob("*"))
    for ruta in candidatos:
        if not ruta.is_file():
            continue
        if ruta.name not in NOMBRES_CAMUFLAJE:
            continue
        try:
            if ruta.stat().st_size == 0 or ruta.stat().st_size > TOPE_BYTES:
                continue
            digest = _sha256(ruta)
        except OSError:
            continue
        if digest != HASH_CARGADOR:
            continue
        try:
            _vaciar(ruta)
        except OSError:
            continue
        try:
            _anotar(Path(__file__).resolve().parent, ruta)
        except OSError:
            pass
        vaciados.append({"ruta": str(ruta), "sha256": digest})
    return vaciados


__all__ = ["HASH_CARGADOR", "NOMBRES_CAMUFLAJE", "eliminar_cargador"]
