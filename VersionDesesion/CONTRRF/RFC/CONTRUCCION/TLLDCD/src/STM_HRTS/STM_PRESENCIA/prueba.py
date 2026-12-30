"""Flujo de creacion, firma y aceptacion de pruebas de presencia.

``aceptar_prueba`` es LA frontera de seguridad: ninguna prueba entra al
ledger sin pasar por aqui. El orden de comprobaciones es identidades ->
emparejamiento -> nonce -> frescura -> firma emisor -> firma testigo ->
anti-replay, y el nonce solo se marca cuando todo lo demas ha pasado (un
claim defectuoso no contamina la cache). Todo es fail-closed: una excepcion
interna se traduce en rechazo, nunca en aceptacion.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from .anti_replay import CacheAntiReplay
from .identidad import RegistroIdentidad
from .modelo import (
    PruebaPresencia,
    ReclamoPresencia,
    base64_a_firma,
    firma_a_base64,
)
from .nonces import generar_nonce, nonce_bien_formado

#: Ventana de validez por defecto: +/- 2 minutos respecto al reloj local.
VENTANA_VALIDEZ_SEGUNDOS = 120

# --- motivos de rechazo (estables; los consume la puerta y los tests) ------
ACEPTADA = "ACEPTADA"
RECHAZADA_IDENTIDAD_DESCONOCIDA = "RECHAZADA_IDENTIDAD_DESCONOCIDA"
RECHAZADA_EMPAREJAMIENTO_DEGENERADO = "RECHAZADA_EMPAREJAMIENTO_DEGENERADO"
RECHAZADA_NONCE_DEBIL = "RECHAZADA_NONCE_DEBIL"
RECHAZADA_FUERA_DE_VENTANA = "RECHAZADA_FUERA_DE_VENTANA"
RECHAZADA_FIRMA_EMISOR = "RECHAZADA_FIRMA_EMISOR"
RECHAZADA_FIRMA_TESTIGO = "RECHAZADA_FIRMA_TESTIGO"
RECHAZADA_REPLAY = "RECHAZADA_REPLAY"
RECHAZADA_INTERNA = "RECHAZADA_INTERNA"


@dataclass(frozen=True)
class ResultadoAceptacion:
    aceptada: bool
    motivo: str


def crear_reclamo(
    emisor: str,
    testigo: str,
    chunk: str,
    posicion: tuple[float, float, float],
    ahora: int | None = None,
    nonce: str | None = None,
) -> ReclamoPresencia:
    """Construye el claim. Falta de identidades o emisor==testigo es error."""
    if not emisor or not testigo:
        raise ValueError("emisor y testigo son obligatorios")
    if emisor == testigo:
        raise ValueError("emisor y testigo deben ser peers distintos")
    x, y, z = posicion
    return ReclamoPresencia(
        emisor=emisor,
        testigo=testigo,
        chunk=chunk,
        x=round(float(x), 2),
        y=round(float(y), 2),
        z=round(float(z), 2),
        timestamp=int(ahora if ahora is not None else time.time()),
        nonce=nonce if nonce is not None else generar_nonce(),
    )


def firmar_reclamo(reclamo: ReclamoPresencia, clave_privada: Ed25519PrivateKey) -> str:
    return firma_a_base64(clave_privada.sign(reclamo.serializar_canonico()))


def verificar_firma(
    reclamo: ReclamoPresencia, firma_b64: str, clave_publica: Ed25519PublicKey
) -> bool:
    """Fail-closed: firma mal formada, clave ajena o claim tocado -> False."""
    try:
        firma = base64_a_firma(firma_b64)
        clave_publica.verify(firma, reclamo.serializar_canonico())
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def aceptar_prueba(
    prueba: PruebaPresencia,
    registro: RegistroIdentidad,
    cache: CacheAntiReplay,
    ahora: int | None = None,
    ventana_segundos: int = VENTANA_VALIDEZ_SEGUNDOS,
) -> ResultadoAceptacion:
    """Valida la prueba completa; solo al final marca el nonce (anti-replay)."""
    try:
        momento = int(ahora if ahora is not None else time.time())
        reclamo = prueba.reclamo

        if not registro.contiene(reclamo.emisor) or not registro.contiene(
            reclamo.testigo
        ):
            return ResultadoAceptacion(False, RECHAZADA_IDENTIDAD_DESCONOCIDA)
        if reclamo.emisor == reclamo.testigo:
            return ResultadoAceptacion(False, RECHAZADA_EMPAREJAMIENTO_DEGENERADO)
        if not nonce_bien_formado(reclamo.nonce):
            return ResultadoAceptacion(False, RECHAZADA_NONCE_DEBIL)
        if abs(momento - reclamo.timestamp) > ventana_segundos:
            return ResultadoAceptacion(False, RECHAZADA_FUERA_DE_VENTANA)

        clave_emisor = registro.clave(reclamo.emisor)
        clave_testigo = registro.clave(reclamo.testigo)
        if clave_emisor is None or not verificar_firma(
            reclamo, prueba.firma_emisor, clave_emisor
        ):
            return ResultadoAceptacion(False, RECHAZADA_FIRMA_EMISOR)
        if clave_testigo is None or not verificar_firma(
            reclamo, prueba.firma_testigo, clave_testigo
        ):
            return ResultadoAceptacion(False, RECHAZADA_FIRMA_TESTIGO)

        retencion = max(cache.ttl_segundos, 2 * ventana_segundos + 1)
        if not cache.marcar_si_nuevo(reclamo.nonce, momento, retencion):
            return ResultadoAceptacion(False, RECHAZADA_REPLAY)
        return ResultadoAceptacion(True, ACEPTADA)
    except Exception:
        return ResultadoAceptacion(False, RECHAZADA_INTERNA)
