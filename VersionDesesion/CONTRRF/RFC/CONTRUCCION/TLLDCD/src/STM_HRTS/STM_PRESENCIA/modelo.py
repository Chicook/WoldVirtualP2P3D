"""Modelos de datos y serializacion canonica de STM_PRESENCIA.

La serializacion canonica ES el contrato de firma: ambas firmas (emisor y
testigo) se calculan sobre ``serializar_canonico(reclamo)`` y cualquier
puerto (C#, GDScript) debe reproducir exactamente estos bytes para que las
firmas cruzadas verifiquen:

  JSON UTF-8, claves ordenadas, sin espacios, caracteres no ASCII sin
  escapar (``ensure_ascii=False``), posiciones redondeadas a 2 decimales.
"""
from __future__ import annotations

import base64
import json
from dataclasses import asdict, dataclass

VERSION_PROTOCOLO = "pop/1.0"


@dataclass(frozen=True)
class ReclamoPresencia:
    """El claim firmado por emisor y testigo. Inmutable por construccion."""

    emisor: str
    testigo: str
    chunk: str
    x: float
    y: float
    z: float
    timestamp: int  # segundos Unix UTC
    nonce: str  # hex, minimo 32 caracteres (128 bits)

    def serializar_canonico(self) -> bytes:
        datos = asdict(self)
        datos["x"] = round(self.x, 2)
        datos["y"] = round(self.y, 2)
        datos["z"] = round(self.z, 2)
        texto = json.dumps(
            datos, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return texto.encode("utf-8")

    def digerir(self) -> str:
        """Hex SHA-256 del reclamo canonico (identidad estable del claim)."""
        import hashlib

        return hashlib.sha256(self.serializar_canonico()).hexdigest()


@dataclass(frozen=True)
class PruebaPresencia:
    """Claim + ambas firmas. ``cid`` se rellena al publicar; no se firma."""

    reclamo: ReclamoPresencia
    firma_emisor: str  # base64 estándar
    firma_testigo: str
    cid: str = ""


def firma_a_base64(firma: bytes) -> str:
    return base64.b64encode(firma).decode("ascii")


def base64_a_firma(firma_b64: str) -> bytes:
    return base64.b64decode(firma_b64.encode("ascii"), validate=True)
