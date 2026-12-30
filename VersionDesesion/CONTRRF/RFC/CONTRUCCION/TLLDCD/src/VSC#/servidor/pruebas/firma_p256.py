"""Firma ECDSA P-256 en Python puro (stdlib) compatible con RedP2P/SenalTunel.cs.

Reproduce lo que hace IdentidadNodo + SenalTunelPublicada:
  - nodo_id = SHA-256 hex del SPKI DER de la clave pública P-256.
  - firma = ECDSA P-256 SHA-256 en formato IEEE P1363 (r||s, 32+32 bytes) base64.
  - canonico = WVP-TUNEL-V1|WoldVirtualP2P3D|1|tunel-metaverso|nodo_id|tunel_id|url|ws|emitida
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import secrets
from urllib.parse import urlsplit

_P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
_A = _P - 3
_B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
_G = (
    0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
)
_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_SPKI_P256 = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")


def _suma(p, q):
    if p is None:
        return q
    if q is None:
        return p
    x1, y1 = p
    x2, y2 = q
    if x1 == x2 and (y1 + y2) % _P == 0:
        return None
    if p == q:
        lam = (3 * x1 * x1 + _A) * pow(2 * y1, -1, _P) % _P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, _P) % _P
    x3 = (lam * lam - x1 - x2) % _P
    y3 = (lam * (x1 - x3) - y1) % _P
    return x3, y3


def _mul(k, p):
    r = None
    while k:
        if k & 1:
            r = _suma(r, p)
        p = _suma(p, p)
        k >>= 1
    return r


class IdentidadTunel:
    def __init__(self):
        self.d = secrets.randbelow(_N - 1) + 1
        q = _mul(self.d, _G)
        assert (q[1] * q[1] - (q[0] ** 3 + _A * q[0] + _B)) % _P == 0
        spki = _SPKI_P256 + b"\x04" + q[0].to_bytes(32, "big") + q[1].to_bytes(32, "big")
        self.clave_publica = base64.b64encode(spki).decode("ascii")
        self.nodo_id = hashlib.sha256(spki).hexdigest()

    def firmar(self, datos: str) -> str:
        z = int.from_bytes(hashlib.sha256(datos.encode("utf-8")).digest(), "big")
        while True:
            k = secrets.randbelow(_N - 1) + 1
            r = _mul(k, _G)[0] % _N
            if r == 0:
                continue
            s = (pow(k, -1, _N) * (z + r * self.d)) % _N
            if s == 0:
                continue
            return base64.b64encode(r.to_bytes(32, "big") + s.to_bytes(32, "big")).decode("ascii")


def derivar_ws(url: str) -> str:
    u = urlsplit(url)
    esquema = "wss" if u.scheme == "https" else "ws"
    puerto_defecto = 443 if u.scheme == "https" else 80
    host = u.hostname or ""
    autoridad = host if (u.port is None or u.port == puerto_defecto) else f"{host}:{u.port}"
    return f"{esquema}://{autoridad}"


def token_hex(bytes_=16) -> str:
    return secrets.token_hex(bytes_)


def senal_firmada(identidad: IdentidadTunel, url: str, tunel_id: str, emitida: str | None = None) -> dict:
    if emitida is None:
        emitida = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ws = derivar_ws(url)
    canonico = "|".join([
        "WVP-TUNEL-V1", "WoldVirtualP2P3D", "1", "tunel-metaverso",
        identidad.nodo_id, tunel_id, url, ws, emitida,
    ])
    return {
        "servicio": "WoldVirtualP2P3D",
        "protocolo": 1,
        "tipo": "tunel-metaverso",
        "nodo_id": identidad.nodo_id,
        "tunel_id": tunel_id,
        "url": url,
        "ws": ws,
        "emitida": emitida,
        "clave_publica": identidad.clave_publica,
        "firma": identidad.firmar(canonico),
    }
