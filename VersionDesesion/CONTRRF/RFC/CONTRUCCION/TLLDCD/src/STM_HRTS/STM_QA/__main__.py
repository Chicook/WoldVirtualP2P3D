"""Consola del subsistema de calidad preventiva STM_QA.

    python STM_HRTS/STM_QA/__main__.py catalogo
    python -m STM_HRTS.STM_QA escanear                 (reglas de convencion)
    python -m STM_HRTS.STM_QA escanear --rutas <dir>
    python -m STM_HRTS.STM_QA ingesta <volcado.json>   (normaliza diagnosticos)
    python -m STM_HRTS.STM_QA puerta                   (paso bloqueante de CI)
    python -m STM_HRTS.STM_QA puerta --reglas QA-MARCADOR-CONFLICTO
    python -m STM_HRTS.STM_QA puerta --dump <volcado.json>
    python -m STM_HRTS.STM_QA informe                  (escaneo + diagnosticos)
    python -m STM_HRTS.STM_QA estado

Codigos de salida: 0 = limpio, 1 = hallazgos/regresiones, 2 = error de uso.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    # Ejecucion directa del fichero: ancla src/ y entra por el paquete real.
    for _padre in Path(__file__).resolve().parents:
        if _padre.joinpath("STM_HRTS", "utils", "add_utils").is_dir():
            sys.path.insert(0, str(_padre))
            break
    from STM_HRTS.STM_QA.catalogo import get_catalogo  # noqa: E402
    from STM_HRTS.STM_QA.ingesta import cargar_diagnosticos, resumen as resumen_diag  # noqa: E402
    from STM_HRTS.STM_QA.motor import MotorCalidad, informe_a_diccionario  # noqa: E402
else:
    from .catalogo import get_catalogo
    from .ingesta import cargar_diagnosticos, resumen as resumen_diag
    from .motor import MotorCalidad, informe_a_diccionario


def _imprimir(datos: object, como_json: bool) -> None:
    if como_json:
        print(json.dumps(datos, indent=2, ensure_ascii=False))
    else:
        print(datos)


def _rutas_argumento(args: argparse.Namespace) -> list[Path] | None:
    return [Path(r) for r in args.rutas] if getattr(args, "rutas", None) else None


def _reglas_argumento(args: argparse.Namespace) -> tuple[frozenset | None, str | None]:
    """Lee ``--reglas`` (ids separados por comas) y valida contra el catalogo.

    Un id desconocido NUNCA debe pasar en silencio: dejaria el gate de CI
    vacio (exito por ausencia) en vez de bloqueado. Devuelve ``(ids, error)``.
    """
    crudo = getattr(args, "reglas", None)
    if not crudo:
        return None, None
    ids = {r.strip() for r in crudo.split(",") if r.strip()}
    conocidas = {r.id for r in get_catalogo().reglas}
    desconocidas = sorted(ids - conocidas)
    if desconocidas:
        return None, (
            f"regla(s) desconocida(s): {', '.join(desconocidas)}; "
            f"disponibles: {', '.join(sorted(conocidas))}"
        )
    return frozenset(ids), None


# ------------------------------------------------------------------ ordenes
def _cmd_catalogo(args: argparse.Namespace) -> int:
    datos = get_catalogo().como_diccionario()
    if args.json:
        _imprimir(datos, True)
        return 0
    print(f"Catalogo v{datos['version']}  ({datos['ruta']})")
    print(f"\nCodigos de diagnostico ({len(datos['diagnosticos'])}):")
    for d in datos["diagnosticos"]:
        print(f"  [{d['severidad']:<5}] {d['codigo']:<8} {d['categoria']:<12} {d['titulo']}")
    print(f"\nReglas de convencion ({len(datos['reglas'])}):")
    for r in datos["reglas"]:
        print(f"  [{r['severidad']:<5}] {r['id']:<24} {r['descripcion']}")
    return 0


def _cmd_escanear(args: argparse.Namespace) -> int:
    reglas, error = _reglas_argumento(args)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    informe = MotorCalidad(_rutas_argumento(args)).escanear(_rutas_argumento(args), reglas)
    if args.json:
        _imprimir(informe_a_diccionario(informe), True)
    else:
        for hallazgo in informe.hallazgos:
            print(hallazgo.como_texto())
        print(f"\n{len(informe.hallazgos)} hallazgos | veredicto: {informe.veredicto()}")
    return 0 if not informe.hallazgos else 1


def _cmd_ingesta(args: argparse.Namespace) -> int:
    diagnosticos = [
        d for f in args.volcado for d in cargar_diagnosticos(Path(f))
    ]
    informe_resumen = resumen_diag(diagnosticos)
    if args.json:
        _imprimir(informe_resumen, True)
        return 0
    for d in diagnosticos:
        print(d.como_texto())
    print(f"\n{informe_resumen['total']} diagnosticos  |  "
          f"por severidad: {informe_resumen['por_severidad']}")
    if informe_resumen["no_catalogados"]:
        print(f"  codigos no catalogados: {informe_resumen['no_catalogados']}")
    return 0 if not diagnosticos else 1


def _cmd_puerta(args: argparse.Namespace) -> int:
    reglas, error = _reglas_argumento(args)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    fuentes = [Path(f) for f in args.dump] if args.dump else None
    resultado = MotorCalidad(_rutas_argumento(args)).puerta(
        _rutas_argumento(args), fuentes, severidad_minima=args.severidad_minima,
        solo_reglas=reglas,
    )
    if args.json:
        _imprimir(resultado, True)
        return 1 if resultado["bloquea"] else 0
    detalle = resultado["detalle"]
    print(f"Escaneo      : {detalle['escaneo']['total']} hallazgos")
    print(f"Diagnosticos : {detalle['diagnosticos']['total']} entradas")
    if resultado["reglas"] is not None:
        print(f"Alcance      : {', '.join(resultado['reglas'])}")
    print(f"Puntuacion   : {resultado['puntos']} | veredicto {resultado['veredicto']}")
    if resultado["incompleto"]:
        # Un barrido truncado nunca se presenta como "sin conflictos" (plan §9.3).
        print("Cobertura    : INCOMPLETA (inventario por encima del limite)")
    if resultado["bloquea"]:
        print("\nPUERTA: BLOQUEADA")
    elif resultado["incompleto"]:
        print("\nPUERTA: ABIERTA (cobertura incompleta, revise los motivos)")
    else:
        print("\nPUERTA: ABIERTA (sin regresiones)")
    for motivo in resultado["motivos"]:
        print(f"  - {motivo}")
    return 1 if resultado["bloquea"] else 0


def _cmd_informe(args: argparse.Namespace) -> int:
    reglas, error = _reglas_argumento(args)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    fuentes = [Path(f) for f in args.dump] if args.dump else None
    informe = MotorCalidad(_rutas_argumento(args)).informe(_rutas_argumento(args), fuentes, reglas)
    if args.json:
        _imprimir(informe_a_diccionario(informe), True)
    else:
        for hallazgo in informe.hallazgos:
            print(hallazgo.como_texto())
        for diagnostico in informe.diagnosticos:
            print(diagnostico.como_texto())
        print("\n--- resumen ---")
        _imprimir(informe.resumen, True)
    return 0 if informe.puntos() == 0 else 1


def _cmd_estado(args: argparse.Namespace) -> int:
    datos = MotorCalidad().estado()
    if args.json:
        _imprimir(datos, True)
        return 0
    print(f"Catalogo  : {datos['catalogo']} (v{datos['version_catalogo']})")
    print(f"Contenido : {datos['reglas']} reglas, {datos['codigos']} codigos")
    for raiz in datos["raices"]:
        marca = "ok " if datos["raices_existen"][raiz] else "FALTA"
        print(f"{marca:5} {raiz}")
    return 0


# ------------------------------------------------------------------- parser
def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m STM_HRTS.STM_QA",
        description="Subsistema de calidad preventiva: se adelanta a errores y advertencias.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p_cat = sub.add_parser("catalogo", help="lista codigos de diagnostico y reglas de convencion")
    p_cat.add_argument("--json", action="store_true")
    p_cat.set_defaults(func=_cmd_catalogo)

    p_esc = sub.add_parser("escanear", help="aplica las reglas de convencion al codigo C#")
    p_esc.add_argument("--rutas", nargs="*", default=[], help="raices a escanear (por defecto el visor)")
    p_esc.add_argument("--reglas", default=None,
                       help="acota a estos ids del catalogo (separados por comas)")
    p_esc.add_argument("--json", action="store_true")
    p_esc.set_defaults(func=_cmd_escanear)

    p_ing = sub.add_parser("ingesta", help="normaliza volcados de diagnosticos de VS Code")
    p_ing.add_argument("volcado", nargs="+", help="uno o varios ficheros JSON de diagnosticos")
    p_ing.add_argument("--json", action="store_true")
    p_ing.set_defaults(func=_cmd_ingesta)

    p_pue = sub.add_parser("puerta", help="paso bloqueante para CI: escaneo + diagnosticos")
    p_pue.add_argument("--rutas", nargs="*", default=[])
    p_pue.add_argument("--dump", action="append", default=[], help="volcado de diagnosticos (repetible)")
    p_pue.add_argument("--reglas", default=None,
                       help="alcance del gate: ids del catalogo separados por comas "
                            "(p. ej. QA-MARCADOR-CONFLICTO,QA-MARCADOR-CONFLICTO-DOC)")
    p_pue.add_argument("--severidad-minima", dest="severidad_minima", default="MEDIA",
                       choices=["MEDIA", "ALTA"], help="gravedad que bloquea (por defecto MEDIA)")
    p_pue.add_argument("--json", action="store_true")
    p_pue.set_defaults(func=_cmd_puerta)

    p_inf = sub.add_parser("informe", help="pasada completa: escaneo + diagnosticos")
    p_inf.add_argument("--rutas", nargs="*", default=[])
    p_inf.add_argument("--dump", action="append", default=[])
    p_inf.add_argument("--reglas", default=None,
                       help="acota a estos ids del catalogo (separados por comas)")
    p_inf.add_argument("--json", action="store_true")
    p_inf.set_defaults(func=_cmd_informe)

    p_est = sub.add_parser("estado", help="panorama del subsistema y del catalogo")
    p_est.add_argument("--json", action="store_true")
    p_est.set_defaults(func=_cmd_estado)
    return parser


def _configurar_salida() -> None:
    """Salida UTF-8 al redirigir; en consola se respeta el codepage nativo."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _configurar_salida()
    args = construir_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
