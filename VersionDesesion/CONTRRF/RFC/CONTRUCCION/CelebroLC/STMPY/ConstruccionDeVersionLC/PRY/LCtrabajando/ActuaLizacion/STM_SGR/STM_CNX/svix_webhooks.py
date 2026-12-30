"""Webhooks salientes con Svix (Standard Webhooks) — STM_SGR/STM_CNX.

Envia los eventos clave de WoldVirtualP2P3D (cuentas, avatares y bloques) a
los endpoints de cliente configurados en Svix. Svix firma cada mensaje segun
el estandar Standard Webhooks, reintenta las entregas fallidas y guarda el
registro de entregas.

Variables de entorno:
    SVIX_API_KEY  Token de API de Svix (obligatorio para enviar).
    SVIX_APP_ID   Id de la aplicacion de Svix que agrupa los endpoints.

Uso:
    from STM_SGR.STM_CNX.svix_webhooks import enviar_evento_clave

    enviar_evento_clave("cuenta.creada", {"nick": "usuario123"}, app_id="app_...")
"""
from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

try:
    from svix import Svix
    from svix.api import MessageIn
except ImportError:  # pragma: no cover - el entorno puede no tener svix instalado
    Svix = None  # type: ignore[assignment]
    MessageIn = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

EVENTOS_CLAVE = (
    "cuenta.creada",
    "cuenta.migrada",
    "avatar.original",
    "bloque.minado",
)


def api_key_svix() -> str:
    """Devuelve SVIX_API_KEY del entorno, sin espacios."""
    return os.getenv("SVIX_API_KEY", "").strip()


def app_id_svix() -> str:
    """Devuelve SVIX_APP_ID del entorno (aplicacion de Svix destino)."""
    return os.getenv("SVIX_APP_ID", "").strip()


def svix_configurado() -> bool:
    """Indica si hay credenciales para enviar webhooks por Svix."""
    return bool(api_key_svix() and app_id_svix())


def crear_cliente_svix(api_key: Optional[str] = None) -> Any:
    """Crea un cliente Svix autenticado con la clave indicada o del entorno."""
    if Svix is None:
        raise RuntimeError(
            "El SDK de Svix no esta instalado. Instala la dependencia 'svix'."
        )
    token = (api_key if api_key is not None else api_key_svix()).strip()
    if not token:
        raise RuntimeError("Falta SVIX_API_KEY en el entorno.")
    return Svix(token)


def enviar_evento_clave(
    evento: str,
    datos: Dict[str, Any],
    app_id: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Envia un evento clave como mensaje de Svix (message.create).

    Svix se encarga de firmar con Standard Webhooks, reintentar y registrar
    las entregas. Nunca lanza excepciones: devuelve ``enviado=False`` con el
    motivo si faltan credenciales o si Svix no responde.
    """
    token = api_key_svix()
    destino = (app_id if app_id is not None else app_id_svix()).strip()
    if not token:
        logger.debug("Webhook Svix omitido (%s): falta SVIX_API_KEY.", evento)
        return {"enviado": False, "motivo": "sin_api_key", "evento": evento}
    if not destino:
        logger.debug("Webhook Svix omitido (%s): falta SVIX_APP_ID.", evento)
        return {"enviado": False, "motivo": "sin_app_id", "evento": evento}
    if MessageIn is None:
        return {"enviado": False, "motivo": "sin_sdk", "evento": evento}
    try:
        cliente = crear_cliente_svix(token)
        opciones = {}
        if idempotency_key:
            from svix.api import MessageCreateOptions

            opciones["options"] = MessageCreateOptions(idempotency_key=idempotency_key)
        mensaje = cliente.message.create(
            destino,
            MessageIn(event_type=evento, payload=datos),
            **opciones,
        )
        return {
            "enviado": True,
            "evento": evento,
            "mensaje_id": getattr(mensaje, "id", ""),
        }
    except Exception as exc:  # Svix no debe romper la blockchain ni la app
        logger.warning("No se pudo enviar el webhook Svix '%s': %s", evento, exc)
        return {
            "enviado": False,
            "motivo": "error_svix",
            "evento": evento,
            "error": str(exc),
        }
