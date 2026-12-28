"""Subrutinas de robustez para el ledger local de la blockchain.

La persistencia del libro mayor debe sobrevivir a cierres forzados, discos
ocupados y archivos truncados. Este módulo concentra las operaciones criticas:

  - ``guardar_ledger_atomico``: escribe a un temporal, hace ``fsync``, rota el
    ledger valido actual a ``.bak`` y reemplaza el archivo principal con
    ``os.replace`` (operacion atomica en el mismo volumen).
  - ``cargar_ledger_resiliente``: lee el principal y, si esta corrupto, intenta
    ``.bak`` y ``.tmp``. Si recupera desde un respaldo, repara el principal.
  - ``comprobar_ledger``: validacion rapida de estructura sin tocar la cadena.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any


def _es_diccionario_json(ruta: Path) -> bool:
    try:
        with open(ruta, "r", encoding="utf-8") as fichero:
            return isinstance(json.load(fichero), dict)
    except (OSError, ValueError, UnicodeError):
        return False


def _sincronizar_directorio(directorio: Path) -> None:
    """Fuerza la entrada de directorio cuando la plataforma lo permite."""
    try:
        descriptor = os.open(str(directorio), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _restaurar_principal(ruta: Path, origen: Path) -> bool:
    """Copia un respaldo valido al nombre principal de forma atomica."""
    if origen == ruta:
        return True
    temporal = ruta.with_suffix(".restore.tmp")
    try:
        shutil.copy2(origen, temporal)
        os.replace(temporal, ruta)
        _sincronizar_directorio(ruta.parent)
        return True
    except OSError:
        try:
            temporal.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def guardar_ledger_atomico(ruta: Path, datos: dict[str, Any]) -> bool:
    """Persiste el ledger sin exponer un archivo a medio escribir.

    El respaldo solo se rota si el ledger actual es JSON valido; asi un archivo
    concurrentemente corrupto no destruye el ultimo respaldo sano.
    """
    ruta = Path(ruta)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        respaldo = ruta.with_suffix(".bak")
        with open(temporal, "w", encoding="utf-8") as fichero:
            json.dump(datos, fichero, indent=2, ensure_ascii=False)
            fichero.flush()
            os.fsync(fichero.fileno())
        if ruta.exists() and _es_diccionario_json(ruta):
            shutil.copy2(ruta, respaldo)
        os.replace(temporal, ruta)
        _sincronizar_directorio(ruta.parent)
        return True
    except (OSError, TypeError, ValueError):
        try:
            ruta.with_suffix(".tmp").unlink(missing_ok=True)
        except OSError:
            pass
        return False


def cargar_ledger_resiliente(ruta: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Devuelve ``(datos, origen)`` intentando principal, respaldo y temporal.

    Si el principal estaba corrupto y se recupera desde un respaldo, se repara
    el principal antes de devolverlo para que el siguiente guardado no vuelva a
    partir del archivo danado.
    """
    ruta = Path(ruta)
    candidatos = (
        (ruta, "principal"),
        (ruta.with_suffix(".bak"), "respaldo"),
        (ruta.with_suffix(".tmp"), "temporal"),
    )
    for candidato, origen in candidatos:
        if not candidato.exists():
            continue
        try:
            with open(candidato, "r", encoding="utf-8") as fichero:
                datos = json.load(fichero)
        except (OSError, ValueError, UnicodeError):
            continue
        if not isinstance(datos, dict):
            continue
        if candidato != ruta:
            _restaurar_principal(ruta, candidato)
        return datos, origen
    return None, None


def comprobar_ledger(ruta: Path) -> bool:
    """Comprueba que el ledger existe, es un objeto JSON y contiene una cadena."""
    try:
        with open(ruta, "r", encoding="utf-8") as fichero:
            datos = json.load(fichero)
    except (OSError, ValueError, UnicodeError):
        return False
    return isinstance(datos, dict) and isinstance(datos.get("cadena"), list)
