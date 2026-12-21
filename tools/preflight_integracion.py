#!/usr/bin/env python3
"""Preflight de integracion (F20): mide conflictos de un merge y audita su deuda.

Dos modos deterministas, sin red ni dependencias externas:

* `--base REF --head REF`: simula el merge con `git merge-tree` (no toca el arbol,
  no crea ramas) y devuelve conflicto por ruta, tipo, zona afectada y deriva
  (merge-base, commits adelante/detras). Sale 1 si hay conflictos.
* `--auditar`: audita el arbol versionado en busca de las causas estructurales
  que multiplican conflictos: artefactos de estado en `.dev` y workflows CI
  duplicados fuera de `.github/workflows`. Sale 1 si encuentra hallazgos; en
  modo `--solo-informe` sale 0 para usar como linea base antes de limpiar.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

_ZONAS = (
    ("CI/workflows", re.compile(
        r"^(?:\.github/|VersionDesesion/.*?/\.dev/(?:\.github|SubSistemaRTS/\.github)/"
        r"|VersionDesesion/.*?/STM_HRTS/(?:STM_DEF/)?\.github/)")),
    (".dev/estado-herramientas", re.compile(r"(?:^|/)\.dev/")),
    ("VERSION.json", re.compile(r"(?:^|/)VERSION\.json$")),
    ("VSC# C#/MSBuild", re.compile(r"(?:^|/)VSC#/")),
    ("MTBGT 3D/GDScript", re.compile(r"(?:^|/)MTBGT/")),
    ("STM_HRTS/QA", re.compile(r"(?:^|/)STM_HRTS/")),
    ("SistemaPrincipal/PRY", re.compile(r"(?:^|/)SistemaPrincipal/PRY/")),
    (".gitignore", re.compile(r"(?:^|/)\.gitignore$")),
)

_ARTEFACTO = re.compile(
    r"^VersionDesesion/.*?/\.dev/"
    r"(?:CS/(?:runtime|build|Publicacion|tmp|\.dotnet|\.nuget)/"
    r"|CopiaDeReferencia/"
    r"|rebuild287/"
    r"|_mw_mergebase\.cs$"
    r"|.*/runtime/"
    r"|.*/(?:\.arranque_ok|\.extracted)$)"
)

_RE_CONFLICTO = re.compile(r"CONFLICT \(([^)]+)\):")
_RE_WORKFLOW = re.compile(r"^\.github/workflows/[^/]+\.ya?ml$")
_RE_WORKFLOW_ESPEJO = re.compile(r"(?<!^)(?:^|/)\.github/workflows/[^/]+\.ya?ml$")
_RE_BLOQUE_ESPEJO = re.compile(r"/(?:\.dev|STM_HRTS|SubSistemaRTS)/")
_CANONICO = ".github/workflows/"


def _git(raiz: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(raiz), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _ref_valida(raiz: Path, ref: str) -> bool:
    return _git(raiz, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode == 0


def _tipo_conflicto(tipo: str) -> str:
    for prefijo in ("modify/delete", "rename/delete", "rename/rename", "add/add", "content"):
        if tipo.startswith(prefijo):
            return prefijo
    return tipo


def zona_de(ruta: str) -> str:
    for nombre, patron in _ZONAS:
        if patron.search(ruta):
            return nombre
    return "otros"


def _fecha_commit(raiz: Path, ref: str) -> str:
    r = _git(raiz, "show", "-s", "--format=%cs", ref)
    return r.stdout.strip() if r.returncode == 0 else ""


def _parsear_salida_merge_tree(salida: str) -> tuple[list[str], dict[str, int]]:
    lineas = salida.splitlines()
    rutas: list[str] = []
    if lineas:
        for linea in lineas[1:]:
            if not linea.strip():
                break
            rutas.append(linea.strip())
    tipos: dict[str, int] = {}
    for tipo in _RE_CONFLICTO.findall(salida):
        clave = _tipo_conflicto(tipo)
        tipos[clave] = tipos.get(clave, 0) + 1
    return rutas, tipos


def simular_merge(raiz: Path | str, base: str, head: str) -> dict:
    raiz = Path(raiz).resolve()
    if not _ref_valida(raiz, base):
        raise ValueError(f"referencia base invalida: {base}")
    if not _ref_valida(raiz, head):
        raise ValueError(f"referencia head invalida: {head}")
    mb = _git(raiz, "merge-base", base, head)
    if mb.returncode != 0 or not mb.stdout.strip():
        raise ValueError(f"sin ancestro comun entre {base} y {head}")
    merge_base = mb.stdout.strip().splitlines()[0]
    ahead = int(_git(raiz, "rev-list", "--count", f"{merge_base}..{head}").stdout.strip() or 0)
    behind = int(_git(raiz, "rev-list", "--count", f"{merge_base}..{base}").stdout.strip() or 0)
    r = _git(raiz, "merge-tree", "--write-tree", "--name-only", base, head)
    salida = (r.stdout or "") + (r.stderr or "")
    rutas, tipos = _parsear_salida_merge_tree(salida)
    if r.returncode not in (0, 1):
        raise ValueError(f"git merge-tree fallo (rc={r.returncode}): {salida.strip()[:400]}")
    zonas: dict[str, int] = {}
    for ruta in rutas:
        z = zona_de(ruta)
        zonas[z] = zonas.get(z, 0) + 1
    return {
        "base": base,
        "head": head,
        "merge_base": merge_base,
        "fecha_merge_base": _fecha_commit(raiz, merge_base),
        "fecha_base": _fecha_commit(raiz, base),
        "fecha_head": _fecha_commit(raiz, head),
        "ahead": ahead,
        "behind": behind,
        "conflictos": len(rutas),
        "rutas": rutas,
        "tipos": dict(sorted(tipos.items())),
        "zonas": dict(sorted(zonas.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def _archivos_versionados(raiz: Path) -> list[str]:
    r = _git(raiz, "ls-files", "-z")
    if r.returncode != 0:
        return []
    return [p for p in r.stdout.split("\0") if p]


def _leer_texto(raiz: Path, rel: str) -> str:
    try:
        return (raiz / rel).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return ""


def auditar_arbol(raiz: Path | str) -> dict:
    raiz = Path(raiz).resolve()
    archivos = _archivos_versionados(raiz)
    artefactos = [p for p in archivos if _ARTEFACTO.search(p)]
    canonicos = {p.rsplit("/", 1)[-1]: p for p in archivos if _RE_WORKFLOW.match(p)}
    espejos = []
    for p in archivos:
        if p.startswith(_CANONICO) or not _RE_WORKFLOW_ESPEJO.search(p):
            continue
        if not _RE_BLOQUE_ESPEJO.search(p):
            continue
        nombre = p.rsplit("/", 1)[-1]
        canonico = canonicos.get(nombre)
        if canonico is None:
            estado = "sin-canonico"
        elif _leer_texto(raiz, p) == _leer_texto(raiz, canonico):
            estado = "identico"
        else:
            estado = "divergente"
        espejos.append({"ruta": p, "canonico": canonico, "estado": estado})
    return {
        "artefactos": artefactos,
        "workflows_espejo": espejos,
        "workflows_canonicos": sorted(canonicos.values()),
        "total_artefactos": len(artefactos),
        "total_espejos": len(espejos),
        "total_espejos_divergentes": sum(1 for e in espejos if e["estado"] == "divergente"),
        "total_hallazgos": len(artefactos) + len(espejos),
    }


def _imprimir_merge(res: dict) -> None:
    print(f"[preflight] base={res['base']} ({res['fecha_base']}) head={res['head']} ({res['fecha_head']})")
    print(
        f"[preflight] merge-base={res['merge_base'][:12]} ({res['fecha_merge_base']}) "
        f"ahead={res['ahead']} behind={res['behind']}"
    )
    if res["conflictos"] == 0:
        print("[preflight] RESULTADO: LIMPIO (0 conflictos)")
        return
    tipos = ", ".join(f"{k}={v}" for k, v in res["tipos"].items()) or "sin-detalle"
    print(f"[preflight] RESULTADO: CONFLICTOS ({res['conflictos']} rutas; tipos: {tipos})")
    print("[preflight] zonas: " + ", ".join(f"{k}={v}" for k, v in res["zonas"].items()))
    for ruta in res["rutas"]:
        print(f"[preflight][conflicto][{zona_de(ruta)}] {ruta}")


def _imprimir_auditoria(res: dict) -> None:
    print(
        f"[auditoria] artefactos rastreados={res['total_artefactos']} "
        f"workflows-espejo={res['total_espejos']} "
        f"(divergentes={res['total_espejos_divergentes']}) "
        f"hallazgos={res['total_hallazgos']}"
    )
    for e in res["workflows_espejo"]:
        print(f"[auditoria][workflow][{e['estado']}] {e['ruta']}")
    for a in res["artefactos"][:20]:
        print(f"[auditoria][artefacto] {a}")
    if res["total_artefactos"] > 20:
        print(f"[auditoria][artefacto] ... y {res['total_artefactos'] - 20} mas")
    if res["total_hallazgos"] == 0:
        print("[auditoria] RESULTADO: OK")
    else:
        print(f"[auditoria] RESULTADO: {res['total_hallazgos']} hallazgo(s)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Preflight de integracion entre ramas")
    parser.add_argument("--raiz", type=Path, default=RAIZ, help="raiz del repositorio")
    parser.add_argument("--base", help="referencia base del merge (p. ej. origin/DevQoderIA)")
    parser.add_argument("--head", help="referencia cabeza del merge (p. ej. origin/DevOpenCodeIA)")
    parser.add_argument("--auditar", action="store_true", help="auditar deuda estructural del arbol")
    parser.add_argument("--solo-informe", action="store_true", help="en --auditar, salir 0 aunque haya hallazgos")
    parser.add_argument("--json", action="store_true", help="salida JSON")
    args = parser.parse_args(argv)

    if args.auditar and (args.base or args.head):
        parser.error("--auditar no se combina con --base/--head")
    if not args.auditar and not (args.base and args.head):
        parser.error("indica --auditar o las dos referencias --base y --head")

    if args.auditar:
        res = auditar_arbol(args.raiz)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _imprimir_auditoria(res)
        if res["total_hallazgos"] == 0 or args.solo_informe:
            return 0
        return 1

    try:
        res = simular_merge(args.raiz, args.base, args.head)
    except ValueError as exc:
        print(f"[preflight][ERROR] {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _imprimir_merge(res)
    return 0 if res["conflictos"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
