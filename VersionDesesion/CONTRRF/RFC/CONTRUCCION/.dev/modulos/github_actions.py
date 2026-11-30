"""Gestión de la ubicación canónica de workflows dentro del entorno .dev.

Por decisión del proyecto, los archivos editables de GitHub Actions se guardan
en ``.dev/.github/workflows``. GitHub solo ejecuta workflows versionados en
``/.github/workflows``; mantenerlos exclusivamente en .dev desactiva la CI del
repositorio hasta que se cambie esa decisión.
"""
from __future__ import annotations

from typing import TypedDict

from .rutas import DEV_GITHUB_WORKFLOWS_DIR, REPO_ROOT


class EstadoWorkflows(TypedDict):
    directorio_canonico: str
    workflows: list[str]
    raiz_github_presente: bool
    ci_activa: bool
    aviso: str


def centralizar_workflows_github() -> EstadoWorkflows:
    """Fija y reporta los workflows editables en ``.dev/.github/workflows``.

    No crea ni copia archivos en ``/.github``. Esa carpeta raíz se reserva al
    mecanismo de descubrimiento de GitHub y solo puede habilitarse cambiando la
    política de centralización.
    """
    DEV_GITHUB_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    nombres = sorted(
        ruta.name
        for ruta in DEV_GITHUB_WORKFLOWS_DIR.iterdir()
        if ruta.is_file() and ruta.suffix.lower() in {".yml", ".yaml"}
    )
    raiz_github = REPO_ROOT / ".github"
    workflows_raiz = raiz_github / "workflows"
    ci_activa = workflows_raiz.is_dir() and any(
        ruta.is_file() for patron in ("*.yml", "*.yaml") for ruta in workflows_raiz.glob(patron)
    )
    aviso = (
        "GitHub Actions no descubrirá los workflows mientras no estén en /.github/workflows."
        if not ci_activa
        else "Hay workflows en la ruta de descubrimiento de GitHub."
    )
    return {
        "directorio_canonico": str(DEV_GITHUB_WORKFLOWS_DIR),
        "workflows": nombres,
        "raiz_github_presente": raiz_github.exists(),
        "ci_activa": ci_activa,
        "aviso": aviso,
    }
