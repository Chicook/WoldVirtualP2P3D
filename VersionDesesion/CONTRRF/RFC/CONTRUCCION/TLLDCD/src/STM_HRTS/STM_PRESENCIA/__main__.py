"""Puerta de verificacion de STM_PRESENCIA.

Ejecuta el ejercicio completo del nucleo en memoria: escenario valido,
replay, nonce debil, claim caducado y firma cruzada con clave ajena. Cualquier
garantia roja cierra la puerta (exit 1); si todo se rechaza o acepta como
debe, la puerta queda ABIERTA (exit 0).

    python -m STM_HRTS.STM_PRESENCIA puerta
"""
from __future__ import annotations

import argparse
import sys
import time

from . import (  # noqa: F401  (re-exporta el contrato publico)
    CacheAntiReplay,
    PruebaPresencia,
    RegistroIdentidad,
    aceptar_prueba,
    crear_reclamo,
    firmar_reclamo,
)
from .prueba import (
    ACEPTADA,
    RECHAZADA_FIRMA_EMISOR,
    RECHAZADA_FUERA_DE_VENTANA,
    RECHAZADA_NONCE_DEBIL,
    RECHAZADA_REPLAY,
)


def _escenario_valido():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )

    priv_e = Ed25519PrivateKey.generate()
    priv_t = Ed25519PrivateKey.generate()
    registro = RegistroIdentidad()
    registro.registrar("peer-emisor", priv_e.public_key())
    registro.registrar("peer-testigo", priv_t.public_key())
    ahora = int(time.time())
    reclamo = crear_reclamo(
        "peer-emisor", "peer-testigo", "embossed_0_0", (1.5, 0.0, -2.25), ahora=ahora
    )
    prueba = PruebaPresencia(
        reclamo=reclamo,
        firma_emisor=firmar_reclamo(reclamo, priv_e),
        firma_testigo=firmar_reclamo(reclamo, priv_t),
    )
    return priv_e, priv_t, registro, prueba, ahora


def _chequeo(nombre: str, condicion: bool, detalle: str) -> bool:
    marca = "ok" if condicion else "FALLO"
    print(f"  [{marca}] {nombre}: {detalle}")
    return condicion


def cmd_puerta(args: argparse.Namespace) -> int:
    print("== STM_PRESENCIA: ejercicio del nucleo ==")
    todo_ok = True

    priv_e, priv_t, registro, prueba, ahora = _escenario_valido()

    cache = CacheAntiReplay()
    r1 = aceptar_prueba(prueba, registro, cache, ahora=ahora)
    todo_ok &= _chequeo("escenario valido", r1.aceptada and r1.motivo == ACEPTADA, r1.motivo)

    r2 = aceptar_prueba(prueba, registro, cache, ahora=ahora)
    todo_ok &= _chequeo("replay rechazado", not r2.aceptada and r2.motivo == RECHAZADA_REPLAY, r2.motivo)

    _, _, registro3, prueba3, ahora3 = _escenario_valido()
    debil = PruebaPresencia(
        reclamo=prueba3.reclamo.__class__(
            **{**prueba3.reclamo.__dict__, "nonce": "a1b2c3d4"}
        ),
        firma_emisor=prueba3.firma_emisor,
        firma_testigo=prueba3.firma_testigo,
    )
    r3 = aceptar_prueba(debil, registro3, CacheAntiReplay(), ahora=ahora3)
    todo_ok &= _chequeo("nonce debil rechazado", not r3.aceptada and r3.motivo == RECHAZADA_NONCE_DEBIL, r3.motivo)

    _, _, registro4, prueba4, ahora4 = _escenario_valido()
    caduco = PruebaPresencia(
        reclamo=prueba4.reclamo.__class__(
            **{**prueba4.reclamo.__dict__, "timestamp": ahora4 - 10_000}
        ),
        firma_emisor=firmar_reclamo(
            prueba4.reclamo.__class__(
                **{**prueba4.reclamo.__dict__, "timestamp": ahora4 - 10_000}
            ),
            priv_e,
        ),
        firma_testigo=firmar_reclamo(
            prueba4.reclamo.__class__(
                **{**prueba4.reclamo.__dict__, "timestamp": ahora4 - 10_000}
            ),
            priv_t,
        ),
    )
    r4 = aceptar_prueba(caduco, registro4, CacheAntiReplay(), ahora=ahora4)
    todo_ok &= _chequeo("claim caducado rechazado", not r4.aceptada and r4.motivo == RECHAZADA_FUERA_DE_VENTANA, r4.motivo)

    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )

    priv_intruso = Ed25519PrivateKey.generate()
    _, _, registro5, prueba5, ahora5 = _escenario_valido()
    suplantada = PruebaPresencia(
        reclamo=prueba5.reclamo,
        firma_emisor=firmar_reclamo(prueba5.reclamo, priv_intruso),
        firma_testigo=prueba5.firma_testigo,
    )
    r5 = aceptar_prueba(suplantada, registro5, CacheAntiReplay(), ahora=ahora5)
    todo_ok &= _chequeo("clave ajena rechazada", not r5.aceptada and r5.motivo == RECHAZADA_FIRMA_EMISOR, r5.motivo)

    if todo_ok:
        print("PUERTA: ABIERTA (todas las garantias se ejercitan en verde)")
        return 0
    print("PUERTA: CERRADA (hay garantias rotas)")
    return 1


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="STM_PRESENCIA")
    sub = parser.add_subparsers(dest="comando", required=True)
    p_puerta = sub.add_parser("puerta", help="ejercicio completo del nucleo")
    p_puerta.set_defaults(func=cmd_puerta)
    return parser


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            if (flujo.encoding or "").lower().replace("-", "") != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = construir_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
