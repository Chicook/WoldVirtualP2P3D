"""Subsistema RTS — Reubicación DRTSTM (Directorio Raíz → Temporales y Sistema)
WoldVirtualP2P3D · Taller modular (.dev)

Reúne en un único punto la higiene del árbol del repositorio que antes vivía
dispersa en ``modulos/entorno.py``:

- Detectar artefactos sueltos en la raíz (todo lo que no sea canónico).
- Reubicarlos dentro de ``.dev`` — la carpeta de dependencias del taller —
  nunca borrarlos: los temporales (``_tmp_*``, cachés, ``bin/obj``, ``*.log``)
  van a ``.dev/tmp`` y el resto a ``.dev/Reubicados``.
- Traer ``pytest.ini`` de la raíz a ``.dev/pytest.ini``.
- Limpiar ``.pytest_cache`` / ``.ruff_cache`` sueltas en la raíz.
- Mantener los workflows de GitHub en el canónico
  ``.dev/SubSistemaRTS/.github/workflows``: los que aparezcan en la raíz se
  absorben como respaldo y la raíz queda limpia. GitHub Actions solo descubre
  ``<raíz>/.github/workflows``, así que el despliegue a la raíz es una acción
  explícita (``github desplegar``) para cuando se quiera que Actions ejecute.

Jerarquía: este fichero vive en
``<raíz>/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/SubSistemaRTS/`` y deriva
sus rutas de ``__file__`` (misma jerarquía que ``modulos/rutas.py``, sin
importarlo para no crear un ciclo de importación con ``modulos.entorno``, que
delega aquí de forma perezosa).

Uso:
    python ReubicacionDRTSTM.py estado
    python ReubicacionDRTSTM.py reubicar [--aplicar] [--forzar]
    python ReubicacionDRTSTM.py github [verificar|sincronizar|desplegar|limpiar]
    python ReubicacionDRTSTM.py pytest-ini
    python ReubicacionDRTSTM.py cache
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# --- Jerarquía canónica (espejo de modulos/rutas.py) ------------------------
SUB_DIR: Path = Path(__file__).resolve().parent
DEV_DIR: Path = SUB_DIR.parent
REPO_ROOT: Path = DEV_DIR.parents[4]

CANONICOS_RAIZ = frozenset({
    ".git", ".github", ".gitattributes", ".gitignore",
    "LICENSE", "README.md", "README_EN.md", "VersionDesesion",
})

PREFIJOS_TEMPORALES = ("_tmp_",)
NOMBRES_TEMPORALES = frozenset({
    ".pytest_cache", ".ruff_cache", "__pycache__", "bin", "obj",
    "dist", "build", "node_modules", ".venv", "venv",
})
SUFIJOS_TEMPORALES = (".log", ".tmp", ".part")

_CONTENIDO_PYTEST_INI = (
    "[pytest]\n"
    "cache_dir = .pytest_cache\n"
    "testpaths = tests ../TLLDCD/src/tests ../STM_RFC/STM_RFPRMN/tests\n"
    "pythonpath = ../TLLDCD/src ../STM_RFC/STM_RFPRMN ../../../../.. .\n"
    "python_files = test_*.py\n"
    "python_classes = Test*\n"
    "python_functions = test_*\n"
)


def _resolver(raiz: Optional[Path]) -> Tuple[Path, Path]:
    """Devuelve (raíz del repositorio, carpeta .dev) para la raíz indicada."""
    if raiz is None:
        return REPO_ROOT, DEV_DIR
    raiz_res = Path(raiz).resolve()
    return raiz_res, raiz_res / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / ".dev"


def _contenida(ruta: Path, base: Path) -> bool:
    """True si ``ruta`` queda estrictamente dentro de ``base``."""
    try:
        Path(ruta).resolve().relative_to(Path(base).resolve())
        return True
    except ValueError:
        return False


def _borrar(ruta: Path) -> None:
    if ruta.is_dir() and not ruta.is_symlink():
        shutil.rmtree(ruta)
    else:
        ruta.unlink()


def _es_temporal(nombre: str) -> bool:
    return (
        nombre in NOMBRES_TEMPORALES
        or nombre.startswith(PREFIJOS_TEMPORALES)
        or nombre.endswith(SUFIJOS_TEMPORALES)
    )


def listar_sueltos_raiz(raiz: Optional[Path] = None) -> List[Path]:
    """Elementos de la raíz que no son canónicos (todo debe vivir en .dev)."""
    raiz, _ = _resolver(raiz)
    if not raiz.is_dir():
        return []
    return sorted(p for p in raiz.iterdir() if p.name not in CANONICOS_RAIZ)


def destino_reubicacion(nombre: str, raiz: Optional[Path] = None) -> Path:
    """Carpeta destino dentro de .dev: temporales a .dev/tmp, resto a .dev/Reubicados."""
    _, dev = _resolver(raiz)
    return dev / ("tmp" if _es_temporal(nombre) else "Reubicados") / nombre


def reubicar_sueltos_raiz(
    aplicar: bool = False,
    forzar: bool = False,
    raiz: Optional[Path] = None,
) -> Dict[str, Any]:
    """Mueve los sueltos de la raíz a .dev. Por defecto solo planifica (dry-run).

    Nunca sobrescribe un destino existente salvo ``forzar=True``; nunca borra
    el origen si el movimiento falla.
    """
    raiz, _ = _resolver(raiz)
    resultado: Dict[str, Any] = {
        "aplicar": aplicar,
        "planificados": [],
        "movidos": [],
        "conflictos": [],
        "errores": [],
    }
    for origen in listar_sueltos_raiz(raiz):
        destino = destino_reubicacion(origen.name, raiz)
        if not _contenida(destino, raiz):
            resultado["errores"].append(f"{origen.name}: destino fuera del repositorio ({destino})")
            continue
        movimiento = {
            "origen": str(origen.relative_to(raiz)),
            "destino": str(destino.relative_to(raiz)),
        }
        resultado["planificados"].append(movimiento)
        if not aplicar:
            continue
        if destino.exists():
            if not forzar:
                resultado["conflictos"].append(
                    f"{origen.name}: ya existe {destino.relative_to(raiz)}"
                )
                continue
            try:
                _borrar(destino)
            except OSError as err:
                resultado["errores"].append(f"{origen.name}: no se pudo reemplazar el destino ({err})")
                continue
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(origen), str(destino))
            resultado["movidos"].append(movimiento)
        except OSError as err:
            resultado["errores"].append(f"{origen.name}: {err}")
    return resultado


def buscar_archivos_dev_desperdigados(raiz: Optional[Path] = None) -> List[Dict[str, str]]:
    """Detecta .yml, configuraciones o artefactos de desarrollo fuera de .dev."""
    raiz, _ = _resolver(raiz)
    patrones = ["*.yml", "*.yaml", "pytest.ini", "tox.ini", ".ruff.toml"]
    contr = raiz / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION"
    dirs_a_revisar = [contr / "TLLDCD" / "src", contr / "STM_RFC"]

    desperdigados: List[Dict[str, str]] = []
    for directorio in dirs_a_revisar:
        if not directorio.is_dir():
            continue
        for patron in patrones:
            for archivo in directorio.rglob(patron):
                desperdigados.append({
                    "archivo": str(archivo.relative_to(raiz)),
                    "tipo": patron,
                    "sugerencia": "Reubicar en .dev o gestionar desde gestor_entorno.py",
                })
    return desperdigados


def traer_pytest_ini(raiz: Optional[Path] = None) -> bool:
    """Trae pytest.ini de la raíz a .dev/pytest.ini con salvaguardas de frontera."""
    raiz, dev = _resolver(raiz)
    ini_raiz = raiz / "pytest.ini"
    ini_dev = dev / "pytest.ini"

    if not (_contenida(ini_raiz, raiz) and _contenida(ini_dev, raiz)):
        raise PermissionError("[VIOLACIÓN DE FRONTERA] Ruta de pytest.ini inválida o fuera del repositorio.")

    movido = False
    if ini_raiz.is_file():
        if ini_raiz.is_symlink():
            try:
                ini_raiz.unlink()
                movido = True
            except OSError as err:
                print(f"[AVISO] Error al eliminar symlink pytest.ini: {err}")
        else:
            try:
                ini_dev.parent.mkdir(parents=True, exist_ok=True)
                ini_dev.write_text(_CONTENIDO_PYTEST_INI, encoding="utf-8")
                ini_raiz.unlink()
                movido = True
                print(f"[OK] pytest.ini traído a: {ini_dev}")
                print(f"[OK] Archivo suelto eliminado de la raíz: {ini_raiz}")
            except OSError as err:
                print(f"[AVISO] Error al mover pytest.ini de raíz a .dev: {err}")
    elif not ini_dev.is_file():
        ini_dev.parent.mkdir(parents=True, exist_ok=True)
        ini_dev.write_text(_CONTENIDO_PYTEST_INI, encoding="utf-8")
        movido = True
        print(f"[OK] pytest.ini inicializado en: {ini_dev}")

    return movido


def limpiar_cache_raiz(raiz: Optional[Path] = None) -> bool:
    """Elimina .pytest_cache/.ruff_cache sueltas en la raíz, con salvaguardas."""
    raiz, _ = _resolver(raiz)
    borrado = False
    for nombre in (".pytest_cache", ".ruff_cache"):
        cache = raiz / nombre
        if cache.parent != raiz.resolve() or not _contenida(cache, raiz):
            continue
        if cache.is_symlink():
            try:
                cache.unlink()
                borrado = True
            except OSError as err:
                print(f"[AVISO SEGURIDAD] Error al desvincular symlink de caché {cache}: {err}")
        elif cache.is_dir():
            try:
                shutil.rmtree(cache)
                borrado = True
            except OSError as err:
                print(f"[AVISO SEGURIDAD] Error al limpiar caché {cache}: {err}")
    return borrado


def _workflows(raiz: Optional[Path]) -> Tuple[Path, Path, Path]:
    """Devuelve (raíz, .dev/SubSistemaRTS/.github/workflows, raíz/.github/workflows)."""
    raiz, dev = _resolver(raiz)
    return raiz, dev / "SubSistemaRTS" / ".github" / "workflows", raiz / ".github" / "workflows"


def verificar_github(raiz: Optional[Path] = None) -> Dict[str, Any]:
    """Compara los workflows canónicos del subsistema con los desplegados en la raíz."""
    _, dev_wf, raiz_wf = _workflows(raiz)
    resultado: Dict[str, Any] = {
        "canonicos": [],
        "desplegados": [],
        "faltantes": [],
        "desactualizados": [],
        "errores": [],
    }
    if not dev_wf.is_dir():
        resultado["errores"].append(f"No existe el directorio canónico: {dev_wf}")
        return resultado

    for ruta_dev in sorted(dev_wf.glob("*.yml")):
        resultado["canonicos"].append(ruta_dev.name)
        ruta_raiz = raiz_wf / ruta_dev.name
        if not ruta_raiz.is_file():
            resultado["faltantes"].append(ruta_dev.name)
        elif ruta_raiz.read_bytes() != ruta_dev.read_bytes():
            resultado["desactualizados"].append(ruta_dev.name)
        else:
            resultado["desplegados"].append(ruta_dev.name)
    return resultado


def sincronizar_github_workflows(
    eliminar_de_raiz: bool = True,
    exportar_a_raiz: bool = False,
    raiz: Optional[Path] = None,
) -> Dict[str, Any]:
    """Consolida los workflows en .dev/SubSistemaRTS/.github/workflows.

    - Absorbe como respaldo los workflows sueltos de la raíz hacia el subsistema.
    - Por defecto deja la raíz limpia: ``eliminar_de_raiz=True`` borra
      ``<raíz>/.github`` solo si todos sus workflows quedaron respaldados.
    - ``exportar_a_raiz=True`` despliega los canónicos en la raíz, único lugar
      donde GitHub Actions los descubre; es una acción explícita y temporal.
    """
    raiz, dev_wf, raiz_wf = _workflows(raiz)
    dev_wf.mkdir(parents=True, exist_ok=True)
    raiz_github = raiz / ".github"

    resultado: Dict[str, Any] = {
        "canonicos": [],
        "absorbidos": [],
        "exportados": [],
        "eliminados_de_raiz": False,
        "errores": [],
    }

    if raiz_wf.is_dir():
        for ruta_raiz in sorted(raiz_wf.glob("*.yml")):
            destino_dev = dev_wf / ruta_raiz.name
            if (
                not destino_dev.is_file()
                or ruta_raiz.stat().st_mtime > destino_dev.stat().st_mtime
            ):
                try:
                    shutil.copy2(ruta_raiz, destino_dev)
                    resultado["absorbidos"].append(ruta_raiz.name)
                except OSError as err:
                    resultado["errores"].append(f"Error al absorber {ruta_raiz.name} hacia .dev: {err}")

    for ruta_dev in sorted(dev_wf.glob("*.yml")):
        resultado["canonicos"].append(ruta_dev.name)

    if exportar_a_raiz:
        raiz_wf.mkdir(parents=True, exist_ok=True)
        for ruta_dev in sorted(dev_wf.glob("*.yml")):
            try:
                shutil.copy2(ruta_dev, raiz_wf / ruta_dev.name)
                resultado["exportados"].append(ruta_dev.name)
            except OSError as err:
                resultado["errores"].append(f"Error al exportar {ruta_dev.name} a la raíz: {err}")
    elif eliminar_de_raiz and raiz_github.is_dir():
        sin_respaldo = [
            p.name for p in raiz_wf.glob("*.yml") if not (dev_wf / p.name).is_file()
        ]
        if sin_respaldo:
            resultado["errores"].append(
                "No se borra .github de la raíz: sin respaldo en .dev: " + ", ".join(sin_respaldo)
            )
        else:
            try:
                shutil.rmtree(raiz_github)
                resultado["eliminados_de_raiz"] = True
            except OSError as err:
                resultado["errores"].append(f"Error al eliminar .github de la raíz: {err}")

    return resultado


def estado(raiz: Optional[Path] = None) -> Dict[str, Any]:
    """Informe completo: sueltos en raíz, configs dispersas y estado de .github."""
    raiz_res, _ = _resolver(raiz)
    return {
        "raiz": str(raiz_res),
        "sueltos": [p.name for p in listar_sueltos_raiz(raiz_res)],
        "desperdigados": buscar_archivos_dev_desperdigados(raiz_res),
        "github": verificar_github(raiz_res),
    }


def _imprimir_estado(informe: Dict[str, Any]) -> None:
    print("=" * 76)
    print("  SUBSISTEMA RTS — REUBICACIÓN DRTSTM")
    print("=" * 76)
    print(f"  Raíz: {informe['raiz']}")
    sueltos = informe["sueltos"]
    print(f"  Sueltos en raíz : {', '.join(sueltos) if sueltos else 'Ninguno'}")
    desp = informe["desperdigados"]
    print(f"  Configs dispersas: {len(desp)}")
    for item in desp:
        print(f"    - {item['archivo']} ({item['tipo']})")
    gh = informe["github"]
    print(f"  Workflows canónicos: {', '.join(gh['canonicos']) if gh['canonicos'] else 'Ninguno'}")
    print(f"  En raíz (iguales): {', '.join(gh['desplegados']) if gh['desplegados'] else 'Ninguno'}")
    if gh["faltantes"]:
        print(f"  Solo en .dev    : {', '.join(gh['faltantes'])} (raíz limpia)")
    if gh["desactualizados"]:
        print(f"  DESACTUALIZADOS : {', '.join(gh['desactualizados'])}")
    for err in gh["errores"]:
        print(f"  [ERROR] {err}")


def main(argv: Optional[List[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        prog="ReubicacionDRTSTM",
        description="Higiene del árbol y gestión del .github canónico (en .dev).",
    )
    sub = parser.add_subparsers(dest="comando")

    sub.add_parser("estado", help="Informe de sueltos, configs dispersas y workflows.")
    p_reubicar = sub.add_parser("reubicar", help="Mueve los sueltos de la raíz a .dev.")
    p_reubicar.add_argument("--aplicar", action="store_true", help="Ejecuta los movimientos (por defecto solo planifica).")
    p_reubicar.add_argument("--forzar", action="store_true", help="Reemplaza destinos existentes en .dev.")

    p_github = sub.add_parser("github", help="Consolida .github en .dev; despliegue a raíz explícito.")
    p_github.add_argument(
        "accion",
        nargs="?",
        default="sincronizar",
        choices=["verificar", "sincronizar", "desplegar", "absorber", "limpiar"],
    )

    sub.add_parser("pytest-ini", help="Trae pytest.ini de la raíz a .dev.")
    sub.add_parser("cache", help="Limpia .pytest_cache/.ruff_cache sueltas en la raíz.")

    args = parser.parse_args(argv)

    if args.comando in (None, "estado"):
        _imprimir_estado(estado())
        return 0

    if args.comando == "reubicar":
        res = reubicar_sueltos_raiz(aplicar=args.aplicar, forzar=args.forzar)
        etiqueta = "MOVIMIENTOS" if res["aplicar"] else "PLAN (dry-run)"
        print("=" * 76)
        print(f"  REUBICACIÓN DE SUELTOS — {etiqueta}")
        print("=" * 76)
        planes = res["movidos"] if res["aplicar"] else res["planificados"]
        if not planes:
            print("  [OK] No hay artefactos sueltos que reubicar.")
        for mov in planes:
            print(f"  {mov['origen']}  ->  {mov['destino']}")
        for conflicto in res["conflictos"]:
            print(f"  [CONFLICTO] {conflicto}")
        for err in res["errores"]:
            print(f"  [ERROR] {err}")
        if not res["aplicar"] and res["planificados"]:
            print("  Usa --aplicar para ejecutar el plan.")
        return 1 if (res["conflictos"] or res["errores"]) else 0

    if args.comando == "github":
        if args.accion == "verificar":
            gh = verificar_github()
            _imprimir_estado(estado())
            return 1 if (gh["faltantes"] or gh["desactualizados"] or gh["errores"]) else 0
        exportar = args.accion == "desplegar"
        res = sincronizar_github_workflows(
            exportar_a_raiz=exportar,
            eliminar_de_raiz=not exportar,
        )
        print("=" * 76)
        print("  CONSOLIDACIÓN DE .github (canónico .dev/SubSistemaRTS; despliegue explícito)")
        print("=" * 76)
        print(f"  Canónicos   : {', '.join(res['canonicos']) if res['canonicos'] else 'Ninguno'}")
        print(f"  Absorbidos  : {', '.join(res['absorbidos']) if res['absorbidos'] else 'Ninguno'}")
        print(f"  Exportados  : {', '.join(res['exportados']) if res['exportados'] else 'Ninguno'}")
        if res["eliminados_de_raiz"]:
            print("  [OK] Raíz limpia: carpeta .github eliminada tras absorber sus workflows.")
        for err in res["errores"]:
            print(f"  [ERROR] {err}")
        return 1 if res["errores"] else 0

    if args.comando == "pytest-ini":
        traer_pytest_ini()
        return 0

    if args.comando == "cache":
        limpiar_cache_raiz()
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
