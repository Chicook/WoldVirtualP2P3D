"""Sincroniza workflows mantenidos en ``.dev`` con la ruta que descubre GitHub.

Las plantillas editables tienen una única fuente en
``CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows``. Este módulo las copia a
``<raíz del repo>/.github/workflows`` para que GitHub Actions las descubra.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import TypedDict

from .rutas import (
    DEV_GITHUB_WORKFLOWS_DIR,
    DEV_DIR,
    REPO_GITHUB_DIR,
    REPO_GITHUB_WORKFLOWS_DIR,
    REPO_ROOT,
)


class EstadoWorkflows(TypedDict):
    directorio_canonico: str
    directorio_destino: str
    workflows: list[str]
    copiados: list[str]
    sin_cambios: list[str]
    divergentes: list[str]
    sobrantes: list[str]
    raiz_github_presente: bool
    ci_activa: bool
    aviso: str


def _esta_dentro(ruta: Path, raiz: Path) -> bool:
    """Devuelve si la ruta, incluso si aún no existe, permanece bajo la raíz."""
    try:
        ruta_resuelta = ruta.resolve()
        raiz_resuelta = raiz.resolve()
        return ruta_resuelta == raiz_resuelta or raiz_resuelta in ruta_resuelta.parents
    except (OSError, RuntimeError, ValueError):
        return False


def _validar_rutas() -> None:
    """Evita escribir mediante enlaces o fuera del checkout."""
    if not _esta_dentro(DEV_GITHUB_WORKFLOWS_DIR, REPO_ROOT):
        raise ValueError("La fuente de workflows queda fuera del repositorio.")
    if not _esta_dentro(REPO_GITHUB_WORKFLOWS_DIR, REPO_ROOT):
        raise ValueError("El destino de workflows queda fuera del repositorio.")

    for ruta in (DEV_DIR / ".github", DEV_GITHUB_WORKFLOWS_DIR, REPO_GITHUB_DIR,
                 REPO_GITHUB_WORKFLOWS_DIR):
        if ruta.is_symlink():
            raise ValueError(f"No se sincronizan workflows a través de enlaces: {ruta}")


def _listar_yaml(directorio: Path) -> list[Path]:
    if not directorio.is_dir():
        return []
    return sorted(
        ruta for ruta in directorio.iterdir()
        if ruta.is_file() and ruta.suffix.lower() in {".yml", ".yaml"}
    )


def _escribir_atomico(destino: Path, contenido: bytes) -> None:
    temporal: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{destino.name}.", suffix=".tmp",
            dir=destino.parent, delete=False,
        ) as archivo:
            temporal = Path(archivo.name)
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, destino)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()


def centralizar_workflows_github(*, sincronizar: bool = True) -> EstadoWorkflows:
    """Copia las fuentes de ``.dev`` a ``/.github/workflows``.

    ``sincronizar=False`` hace solo diagnóstico. La función nunca elimina
    workflows del destino que no tengan una plantilla correspondiente; los
    informa como sobrantes para evitar borrar archivos ajenos.
    """
    _validar_rutas()

    fuentes = _listar_yaml(DEV_GITHUB_WORKFLOWS_DIR)
    destinos = _listar_yaml(REPO_GITHUB_WORKFLOWS_DIR)
    fuentes_por_nombre = {ruta.name: ruta for ruta in fuentes}
    destinos_por_nombre = {ruta.name: ruta for ruta in destinos}
    copiados: list[str] = []
    sin_cambios: list[str] = []
    divergentes: list[str] = []

    if sincronizar and fuentes:
        REPO_GITHUB_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
        _validar_rutas()

    for nombre, fuente in fuentes_por_nombre.items():
        if fuente.is_symlink():
            raise ValueError(f"No se acepta una plantilla workflow enlazada: {fuente}")
        destino = REPO_GITHUB_WORKFLOWS_DIR / nombre
        if destino.is_symlink():
            raise ValueError(f"No se sobrescribe un workflow enlazado: {destino}")

        contenido = fuente.read_bytes()
        if destino.is_file() and destino.read_bytes() == contenido:
            sin_cambios.append(nombre)
            continue

        divergentes.append(nombre)
        if sincronizar:
            _escribir_atomico(destino, contenido)
            copiados.append(nombre)

    destinos_despues = _listar_yaml(REPO_GITHUB_WORKFLOWS_DIR)
    sobrantes = sorted(set(destinos_por_nombre) - set(fuentes_por_nombre))
    ci_activa = bool(destinos_despues)
    if not fuentes:
        aviso = "No hay plantillas YAML en .dev/.github/workflows."
    elif not sincronizar and divergentes:
        aviso = "Hay workflows ausentes o distintos en la raíz; ejecuta 'github sinc'."
    elif sobrantes:
        aviso = "Hay workflows adicionales en la raíz; se conservaron sin cambios."
    elif ci_activa:
        aviso = "Workflows sincronizados; GitHub Actions puede descubrirlos tras commit/push."
    else:
        aviso = "Las plantillas están en .dev; ejecuta 'github sinc' para activar Actions."

    return {
        "directorio_canonico": str(DEV_GITHUB_WORKFLOWS_DIR),
        "directorio_destino": str(REPO_GITHUB_WORKFLOWS_DIR),
        "workflows": [ruta.name for ruta in fuentes],
        "copiados": sorted(copiados),
        "sin_cambios": sorted(sin_cambios),
        "divergentes": sorted(divergentes),
        "sobrantes": sobrantes,
        "raiz_github_presente": REPO_GITHUB_DIR.is_dir(),
        "ci_activa": ci_activa,
        "aviso": aviso,
    }
