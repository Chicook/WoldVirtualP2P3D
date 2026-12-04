"""Cache anti-replay con caducidad para STM_PRESENCIA.

Recuerda los nonces aceptados durante ``ttl_segundos``; un nonce caducado
puede reaparecer (p. ej. reclamo legitimo retransmitido muy tarde), asi que
la caducidad se purga de forma perezosa en cada consulta. En memoria, como
todo el nucleo: el persistence queda para el ledger del visor.
"""
from __future__ import annotations


class CacheAntiReplay:
    def __init__(self, ttl_segundos: int = 600) -> None:
        if ttl_segundos <= 0:
            raise ValueError("ttl_segundos debe ser positivo")
        self._ttl = ttl_segundos
        self._vistos: dict[str, int] = {}  # nonce -> timestamp de aceptacion

    def contiene(self, nonce: str, ahora: int) -> bool:
        self._purga(ahora)
        return nonce in self._vistos

    def marcar(self, nonce: str, ahora: int) -> None:
        self._vistos[nonce] = ahora
        self._purga(ahora)

    def _purga(self, ahora: int) -> None:
        limite = ahora - self._ttl
        self._vistos = {
            nonce: ts for nonce, ts in self._vistos.items() if ts > limite
        }

    def __len__(self) -> int:
        return len(self._vistos)
