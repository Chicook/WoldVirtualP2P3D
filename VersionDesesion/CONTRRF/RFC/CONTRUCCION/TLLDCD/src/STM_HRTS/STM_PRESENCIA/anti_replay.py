"""Cache anti-replay con caducidad para STM_PRESENCIA.

Recuerda los nonces aceptados durante ``ttl_segundos``; la aceptacion y la
consulta son atomicas para que dos peticiones concurrentes no admitan la misma
prueba. La caducidad se purga de forma perezosa en cada consulta.
"""
from __future__ import annotations

from threading import Lock


class CacheAntiReplay:
    def __init__(self, ttl_segundos: int = 600) -> None:
        if ttl_segundos <= 0:
            raise ValueError("ttl_segundos debe ser positivo")
        self._ttl = ttl_segundos
        self._vistos: dict[str, int] = {}  # nonce -> timestamp de caducidad
        self._lock = Lock()

    @property
    def ttl_segundos(self) -> int:
        return self._ttl

    def contiene(self, nonce: str, ahora: int) -> bool:
        with self._lock:
            self._purga(ahora)
            return nonce in self._vistos

    def marcar(self, nonce: str, ahora: int) -> None:
        self.marcar_si_nuevo(nonce, ahora)

    def marcar_si_nuevo(
        self, nonce: str, ahora: int, retencion_segundos: int | None = None
    ) -> bool:
        """Marca el nonce y devuelve True solo si no estaba vigente."""
        retencion = self._ttl if retencion_segundos is None else retencion_segundos
        if retencion <= 0:
            raise ValueError("retencion_segundos debe ser positivo")
        with self._lock:
            self._purga(ahora)
            if nonce in self._vistos:
                return False
            self._vistos[nonce] = ahora + retencion
            return True

    def _purga(self, ahora: int) -> None:
        self._vistos = {
            nonce: caducidad for nonce, caducidad in self._vistos.items()
            if caducidad > ahora
        }

    def __len__(self) -> int:
        with self._lock:
            return len(self._vistos)
