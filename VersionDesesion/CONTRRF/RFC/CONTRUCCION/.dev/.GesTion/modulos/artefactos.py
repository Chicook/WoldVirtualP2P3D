"""Verificación del PCK declarado en ``VERSION.json``.

El ancla de versión no sirve si el artefacto del árbol no coincide. Este módulo
compara tamaño y SHA-256 reales con lo declarado y devuelve un informe que el
gestor puede imprimir o usar como puerta.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict

from .rutas import TLLDCD_SRC

VERSION_JSON = TLLDCD_SRC / "VERSION.json"
PCK = TLLDCD_SRC / "VSC#" / "wvp3d.pck"


def _sha256(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def verificar_pck() -> Dict[str, object]:
    """Devuelve el informe de comparación; ``ok`` es False si no coincide."""
    informe: Dict[str, object] = {
        "version_json": str(VERSION_JSON),
        "pck": str(PCK),
        "ok": False,
        "errores": [],
    }

    if not VERSION_JSON.is_file():
        informe["errores"].append("falta VERSION.json")
        return informe
    if not PCK.is_file():
        informe["errores"].append("falta wvp3d.pck")
        return informe

    declarado = json.loads(VERSION_JSON.read_text(encoding="utf-8"))
    sha_declarado = str(declarado.get("pck_sha256", "")).lower()
    bytes_declarado = declarado.get("pck_bytes")
    sha_real = _sha256(PCK)
    bytes_real = PCK.stat().st_size

    informe.update(
        {
            "declarado": {"sha256": sha_declarado, "bytes": bytes_declarado},
            "real": {"sha256": sha_real, "bytes": bytes_real},
        }
    )

    errores: list[str] = informe["errores"]  # type: ignore[assignment]
    if not sha_declarado:
        errores.append("VERSION.json no declara pck_sha256")
    elif sha_declarado != sha_real:
        errores.append(
            f"sha256 real {sha_real[:12]}… != declarado {sha_declarado[:12]}…"
        )
    if bytes_declarado != bytes_real:
        errores.append(f"tamaño real {bytes_real} B != declarado {bytes_declarado} B")

    informe["ok"] = not errores
    return informe
