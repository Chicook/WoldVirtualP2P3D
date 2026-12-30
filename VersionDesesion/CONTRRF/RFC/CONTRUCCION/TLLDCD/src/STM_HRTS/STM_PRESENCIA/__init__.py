"""STM_PRESENCIA — nucleo de prueba de presencia zero-trust (RFC-P2P-ZT-PRESENCE).

Especificacion ejecutable que endurece el prototipo revisado en el PR #174
(blobs sueltos ``Csharp C#``/``Gdscript`` de la rama DevOpenCodeIA). Aquel
codigo declaraba el flujo pero no lo garantizaba:

  1. el nonce era ``Guid.NewGuid().ToString("N")[..8]`` — 32 bits, repetible
     en horas de partida con pares conectados;
  2. no habia ventana de validez: un claim firmado hace dias seguia acepto;
  3. no habia anti-replay: el mismo claim firmado se aceptaba indefinidamente;
  4. la firma se verificaba contra "una clave", no contra la clave
     registrada del peer que declara el claim — cualquier valida servia;
  5. emisor y testigo no se validaban: bastaba con que firmara alguien.

STM_PRESENCIA implementa cada garantia y la comprueba con tests, de modo que
el port a C# (``Core/Security/ProofOfPresence.cs``) y GDScript
(``Godot/Scripts/PresenceArea.gd``) tenga un contrato ejecutable que cumplir.
Todo es fail-closed: cualquier excepcion interna se convierte en rechazo,
nunca en aceptacion.
"""
from __future__ import annotations

import sys
from pathlib import Path

MARCA_RAIZ: tuple[str, ...] = ("STM_HRTS", "utils", "add_utils")


def anclar_src() -> Path:
    """Devuelve la raiz ``src/`` y la deja disponible en ``sys.path``."""
    raiz: Path | None = None
    for padre in Path(__file__).resolve().parents:
        if padre.joinpath(*MARCA_RAIZ).is_dir():
            raiz = padre
            break
    if raiz is None:
        raiz = Path(__file__).resolve().parents[1]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    return raiz


SRC_DIR: Path = anclar_src()

from .anti_replay import CacheAntiReplay  # noqa: E402
from .identidad import RegistroIdentidad  # noqa: E402
from .modelo import PruebaPresencia, ReclamoPresencia  # noqa: E402
from .nonces import TAMANO_NONCE_BYTES, generar_nonce, nonce_bien_formado  # noqa: E402
from .prueba import (  # noqa: E402
    VENTANA_VALIDEZ_SEGUNDOS,
    ResultadoAceptacion,
    aceptar_prueba,
    crear_reclamo,
    firmar_reclamo,
    verificar_firma,
)

__all__ = [
    "CacheAntiReplay",
    "PruebaPresencia",
    "ReclamoPresencia",
    "RegistroIdentidad",
    "ResultadoAceptacion",
    "TAMANO_NONCE_BYTES",
    "VENTANA_VALIDEZ_SEGUNDOS",
    "aceptar_prueba",
    "crear_reclamo",
    "firmar_reclamo",
    "generar_nonce",
    "nonce_bien_formado",
    "verificar_firma",
]
