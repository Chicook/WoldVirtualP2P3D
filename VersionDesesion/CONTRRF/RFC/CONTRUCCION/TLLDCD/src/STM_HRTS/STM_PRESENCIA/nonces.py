"""Generacion y validacion de nonces para STM_PRESENCIA.

El prototipo revisado truncaba un UUID a 8 caracteres hex (32 bits): con un
par generando un claim por segundo, la colision esperada llega en horas y
el anti-replay deja de significar nada. Aqui el nonce sale de
``secrets.token_hex`` (CSPRNG del SO) con 128 bits por defecto, y la
aceptacion rechaza cualquier nonce que no cumpla el formato completo.
"""
from __future__ import annotations

import secrets

#: 16 bytes = 128 bits de entropia CSPRNG.
TAMANO_NONCE_BYTES = 16

_LONGITUD_NONCE = TAMANO_NONCE_BYTES * 2
_HEX = frozenset("0123456789abcdefABCDEF")


def generar_nonce() -> str:
    """Nonce criptograficamente aleatorio en hex (minusculas, 32 chars)."""
    return secrets.token_hex(TAMANO_NONCE_BYTES)


def nonce_bien_formado(nonce: object) -> bool:
    """True solo si el nonce existe, es hex puro y cubre >=128 bits."""
    return (
        isinstance(nonce, str)
        and len(nonce) >= _LONGITUD_NONCE
        and all(c in _HEX for c in nonce)
    )
