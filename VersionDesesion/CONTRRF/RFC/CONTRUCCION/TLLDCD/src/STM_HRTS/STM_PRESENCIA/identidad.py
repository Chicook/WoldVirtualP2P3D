"""Registro de identidades: el vinculo clave publica <-> peer_id.

Verificar "una firma valida" no basta: hay que verificar que la firma la
emitio LA clave registrada del peer que aparece en el claim. Ese vinculo es
lo que convierte la prueba de presencia en evidencia atribuible. Re-registrar
un peer con otra clave es un error (evita rebinding silencioso); re-registrar
la misma clave es idempotente.
"""
from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class RegistroIdentidad:
    """Mapa inmutable en la practica: peer_id -> clave publica Ed25519."""

    def __init__(self) -> None:
        self._claves: dict[str, Ed25519PublicKey] = {}

    def registrar(self, peer_id: str, clave_publica: Ed25519PublicKey) -> None:
        if not isinstance(peer_id, str) or not peer_id.strip():
            raise ValueError("peer_id vacio")
        previa = self._claves.get(peer_id)
        if previa is not None:
            if previa.public_bytes_raw() == clave_publica.public_bytes_raw():
                return  # idempotente: misma clave, mismo peer
            raise ValueError(f"peer_id ya registrado con otra clave: {peer_id!r}")
        self._claves[peer_id] = clave_publica

    def contiene(self, peer_id: str) -> bool:
        return peer_id in self._claves

    def clave(self, peer_id: str) -> Ed25519PublicKey | None:
        return self._claves.get(peer_id)

    def __len__(self) -> int:
        return len(self._claves)
