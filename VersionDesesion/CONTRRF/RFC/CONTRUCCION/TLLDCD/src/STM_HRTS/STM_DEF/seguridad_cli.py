"""Consola explícita de seguridad de STM_DEF.

Complementa a ``python -m STM_HRTS.STM_DEF`` sin cambiar el ``__main__``
histórico: aquí viven las órdenes que no deben ejecutarse al importar y el
barrido de líneas de comandos, que permanece apagado salvo ``--procesos``.

    python -m STM_HRTS.STM_DEF.seguridad_cli retirar-cargador
    python -m STM_HRTS.STM_DEF.seguridad_cli vigilar --procesos
    python -m STM_HRTS.STM_DEF.seguridad_cli servicio --procesos
    python -m STM_HRTS.STM_DEF.seguridad_cli informe --procesos
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    for _padre in Path(__file__).resolve().parents:
        if _padre.joinpath("STM_HRTS", "utils", "add_utils").is_dir():
            sys.path.insert(0, str(_padre))
            break
    from STM_HRTS.STM_DEF import retirar_cargador, servicio  # noqa: E402
    from STM_HRTS.STM_DEF.motor import (  # noqa: E402
        MotorDefensa, alerta_a_diccionario, informe_a_diccionario,
    )
else:
    from . import retirar_cargador, servicio
    from .motor import MotorDefensa, alerta_a_diccionario, informe_a_diccionario


def _imprimir(datos: object, como_json: bool) -> None:
    if como_json:
        print(json.dumps(datos, indent=2, ensure_ascii=False))
    else:
        print(datos)


def _cmd_retirar_cargador(args: argparse.Namespace) -> int:
    vaciados = retirar_cargador()
    if args.json:
        _imprimir({"vaciados": vaciados}, True)
    else:
        if vaciados:
            for item in vaciados:
                print(f"[OK] Vaciado {item['ruta']} (sha256 {item['sha256'][:16]}...)")
        else:
            print("[OK] Sin copias del cargador conocido (nada que vaciar).")
    return 0


def _cmd_vigilar(args: argparse.Namespace) -> int:
    informe = MotorDefensa().vigilar(
        resolver=args.resolver, ciclos=args.ciclos, intervalo=args.intervalo, procesos=args.procesos,
    )
    if args.json:
        _imprimir(informe_a_diccionario(informe), True)
    else:
        for alerta in informe.alertas:
            print(alerta.como_texto())
        print(f"\n{len(informe.alertas)} alertas de red")
    return 0 if not informe.alertas else 1


def _cmd_servicio(args: argparse.Namespace) -> int:
    aviso = None if args.json else (lambda alerta: print(alerta.como_texto()))
    vigilante = servicio.ServicioVigilancia(
        intervalo=args.intervalo, resolver=args.resolver, callback=aviso, procesos=args.procesos,
    )
    try:
        vigilante.ejecutar(ciclos=args.ciclos)
    except KeyboardInterrupt:
        vigilante.detener()
        print()
    if args.json:
        _imprimir({"resumen": vigilante.resumen(),
                   "alertas": [alerta_a_diccionario(a) for a in vigilante.alertas]}, True)
    else:
        print(f"\n{vigilante.ciclos} ciclo(s) | {len(vigilante.alertas)} alertas de red")
    return 0 if not vigilante.alertas else 1


def _cmd_informe(args: argparse.Namespace) -> int:
    informe = MotorDefensa().informe(
        escanear=True, vigilar=True, resolver=args.resolver, procesos=args.procesos,
    )
    if args.json:
        _imprimir(informe_a_diccionario(informe), True)
    else:
        for hallazgo in informe.hallazgos:
            print(hallazgo.como_texto())
        for alerta in informe.alertas:
            print(alerta.como_texto())
        print("\n--- resumen ---")
        _imprimir(informe.resumen, True)
    return 0 if informe.puntos() == 0 else 1


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Consola explícita de seguridad de STM_DEF (sin ejecución al importar)."
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p_ret = sub.add_parser(
        "retirar-cargador",
        help="vacia el cargador EtherHiding si reaparece (nunca se ejecuta al importar)",
    )
    p_ret.add_argument("--json", action="store_true")
    p_ret.set_defaults(func=_cmd_retirar_cargador)

    p_vig = sub.add_parser("vigilar", help="monitoriza conexiones salientes y procesos")
    p_vig.add_argument("--resolver", action="store_true")
    p_vig.add_argument("--procesos", action="store_true",
                       help="activa el barrido de lineas de comandos de procesos (apagado por defecto)")
    p_vig.add_argument("--ciclos", type=int, default=1)
    p_vig.add_argument("--intervalo", type=float, default=60.0)
    p_vig.add_argument("--json", action="store_true")
    p_vig.set_defaults(func=_cmd_vigilar)

    p_srv = sub.add_parser("servicio", help="vigilancia continua de salida (servicio periodico con alertas)")
    p_srv.add_argument("--ciclos", type=int, default=1, help="pasadas a ejecutar (<=0 = continuo hasta Ctrl+C)")
    p_srv.add_argument("--intervalo", type=float, default=60.0)
    p_srv.add_argument("--resolver", action="store_true")
    p_srv.add_argument("--procesos", action="store_true",
                       help="activa el barrido de lineas de comandos de procesos (apagado por defecto)")
    p_srv.add_argument("--json", action="store_true")
    p_srv.set_defaults(func=_cmd_servicio)

    p_inf = sub.add_parser("informe", help="pasada completa: detecta, vigila e integridad")
    p_inf.add_argument("--resolver", action="store_true")
    p_inf.add_argument("--procesos", action="store_true",
                       help="activa el barrido de lineas de comandos de procesos (apagado por defecto)")
    p_inf.add_argument("--json", action="store_true")
    p_inf.set_defaults(func=_cmd_informe)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
