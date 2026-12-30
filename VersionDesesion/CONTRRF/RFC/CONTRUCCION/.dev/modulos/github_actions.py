"""Gestión de la ubicación canónica de workflows dentro del entorno .dev.

Política del proyecto:
- La copia editable y versionada vive en ``.dev/.github/workflows``.
- ``/.github/workflows`` es solo la ruta de descubrimiento de GitHub Actions.
- ``sincronizar_github_workflows()`` absorbe la raíz hacia .dev y la retira.
- ``desplegar_github_workflows()`` copia lo canónico a la raíz cuando se
  quiera volver a activar la CI en GitHub.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import TypedDict

from .rutas import (
    DEV_GITHUB_WORKFLOWS_DIR,
    REPO_GITHUB_DIR,
    REPO_ROOT,
)

SUFIJOS_WORKFLOW = {".yml", ".yaml"}


class EstadoWorkflows(TypedDict):
    directorio_canonico: str
    workflows: list[str]
    raiz_github_presente: bool
    ci_activa: bool
    aviso: str


def _workflows(directorio: Path) -> list[Path]:
    """Workflows ``*.yml``/``*.yaml`` de un directorio, ordenados por nombre."""
    if not directorio.is_dir():
        return []
    return sorted(
        ruta
        for ruta in directorio.iterdir()
        if ruta.is_file() and ruta.suffix.lower() in SUFIJOS_WORKFLOW
    )


def estado_github() -> dict:
    """Estado del directorio canónico y de la copia de descubrimiento de GitHub."""
    canonicos = _workflows(DEV_GITHUB_WORKFLOWS_DIR)
    raiz = _workflows(REPO_GITHUB_DIR / "workflows")
    desactualizados = [
        ruta.name
        for ruta in raiz
        if (DEV_GITHUB_WORKFLOWS_DIR / ruta.name).is_file()
        and (DEV_GITHUB_WORKFLOWS_DIR / ruta.name).read_bytes() != ruta.read_bytes()
    ]
    aviso = (
        "GitHub Actions no descubrirá los workflows mientras no estén en /.github/workflows. "
        "Usa `desplegar` solo si quieres activar la CI en GitHub."
        if not raiz
        else "Hay workflows en la ruta de descubrimiento de GitHub (/.github/workflows)."
    )
    return {
        "directorio_canonico": str(DEV_GITHUB_WORKFLOWS_DIR),
        "workflows": [ruta.name for ruta in canonicos],
        "raiz_github_presente": REPO_GITHUB_DIR.exists(),
        "workflows_raiz": [ruta.name for ruta in raiz],
        "desactualizados": desactualizados,
        "ci_activa": bool(raiz),
        "aviso": aviso,
    }


def centralizar_workflows_github() -> EstadoWorkflows:
    """Compatibilidad: asegura ``.dev/.github/workflows`` y devuelve su estado.

    No crea ni copia archivos en ``/.github``.
    """
    DEV_GITHUB_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    estado = estado_github()
    return EstadoWorkflows(
        directorio_canonico=estado["directorio_canonico"],
        workflows=estado["workflows"],
        raiz_github_presente=estado["raiz_github_presente"],
        ci_activa=estado["ci_activa"],
        aviso=estado["aviso"],
    )


def sincronizar_github_workflows(
    exportar_a_raiz: bool = False,
    eliminar_de_raiz: bool = True,
) -> dict:
    """Absorbe la raíz hacia ``.dev/.github/workflows`` y retira la raíz.

    - Nunca borra un workflow de la raíz sin copia previa en ``.dev``.
    - Con ``exportar_a_raiz=True`` despliega lo canónico en la raíz (para CI).
    - ``eliminar_de_raiz`` solo actúa cuando todos los workflows de la raíz
      tienen respaldo canónico.
    """
    DEV_GITHUB_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    raiz_workflows = REPO_GITHUB_DIR / "workflows"
    resultado: dict = {
        "canonicos": [],
        "absorbidos": [],
        "exportados": [],
        "eliminados_de_raiz": False,
        "errores": [],
    }

    for ruta_raiz in _workflows(raiz_workflows):
        destino = DEV_GITHUB_WORKFLOWS_DIR / ruta_raiz.name
        if not destino.is_file() or ruta_raiz.stat().st_mtime > destino.stat().st_mtime:
            try:
                shutil.copy2(ruta_raiz, destino)
                resultado["absorbidos"].append(ruta_raiz.name)
            except OSError as err:
                resultado["errores"].append(
                    f"Error al absorber {ruta_raiz.name} hacia .dev: {err}"
                )

    resultado["canonicos"] = [ruta.name for ruta in _workflows(DEV_GITHUB_WORKFLOWS_DIR)]

    if exportar_a_raiz:
        raiz_workflows.mkdir(parents=True, exist_ok=True)
        for ruta_dev in _workflows(DEV_GITHUB_WORKFLOWS_DIR):
            try:
                shutil.copy2(ruta_dev, raiz_workflows / ruta_dev.name)
                resultado["exportados"].append(ruta_dev.name)
            except OSError as err:
                resultado["errores"].append(
                    f"Error al exportar {ruta_dev.name} a la raíz: {err}"
                )
    elif eliminar_de_raiz and REPO_GITHUB_DIR.is_dir():
        sin_respaldo = [
            ruta.name
            for ruta in _workflows(raiz_workflows)
            if not (DEV_GITHUB_WORKFLOWS_DIR / ruta.name).is_file()
        ]
        if sin_respaldo:
            resultado["errores"].append(
                "No se borra .github de la raíz: sin respaldo en .dev: "
                + ", ".join(sin_respaldo)
            )
        else:
            try:
                shutil.rmtree(REPO_GITHUB_DIR)
                resultado["eliminados_de_raiz"] = True
            except OSError as err:
                resultado["errores"].append(
                    f"Error al eliminar .github de la raíz: {err}"
                )

    return resultado


def desplegar_github_workflows() -> dict:
    """Copia los workflows canónicos de ``.dev`` a la raíz para que GitHub los vea."""
    raiz_workflows = REPO_GITHUB_DIR / "workflows"
    raiz_workflows.mkdir(parents=True, exist_ok=True)
    resultado: dict = {"exportados": [], "destino": str(raiz_workflows), "errores": []}
    for ruta_dev in _workflows(DEV_GITHUB_WORKFLOWS_DIR):
        try:
            shutil.copy2(ruta_dev, raiz_workflows / ruta_dev.name)
            resultado["exportados"].append(ruta_dev.name)
        except OSError as err:
            resultado["errores"].append(
                f"Error al exportar {ruta_dev.name} a la raíz: {err}"
            )
    return resultado
