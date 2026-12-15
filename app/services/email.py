"""
Servicio de envío de correos electrónicos mediante Resend.
"""

import logging
from html import escape

import resend
from flask import current_app

from app.models import Message

logger = logging.getLogger(__name__)


def send_contact_notification(message: Message) -> bool:
    """
    Envía una notificación cuando se recibe un mensaje de contacto.

    Devuelve True si Resend acepta el envío y False si se produce
    algún error.
    """

    api_key = current_app.config.get("RESEND_API_KEY")
    sender = current_app.config.get("RESEND_SENDER")
    recipient = current_app.config.get("CONTACT_EMAIL")

    if not api_key or not sender or not recipient:
        logger.error(
            "No se puede enviar el correo: falta configuración de Resend."
        )
        return False

    # Configurar la API Key de Resend.
    resend.api_key = api_key

    # Escapar los datos para evitar introducir HTML no deseado.
    safe_name = escape(message.name)
    safe_email = escape(message.email)
    safe_subject = escape(message.subject)
    safe_message = escape(message.message).replace("\n", "<br>")

    # Preparar el contenido del correo.
    email_params: resend.Emails.SendParams = {
        "from": sender,
        "to": [recipient],
        "reply_to": message.email,
        "subject": f"Nuevo mensaje de contacto: {message.subject}",
        "text": (
            "Has recibido un nuevo mensaje desde tu web personal.\n\n"
            f"Nombre: {message.name}\n"
            f"Correo: {message.email}\n"
            f"Asunto: {message.subject}\n\n"
            f"Mensaje:\n{message.message}"
        ),
        "html": f"""
            <h2>Nuevo mensaje de contacto</h2>
            <p><strong>Nombre:</strong> {safe_name}</p>
            <p><strong>Correo:</strong> {safe_email}</p>
            <p><strong>Asunto:</strong> {safe_subject}</p>
            <hr>
            <h3>Mensaje</h3>
            <p>{safe_message}</p>
        """
    }

    try:
        result = resend.Emails.send(email_params)

        logger.info(
            "Notificación enviada correctamente mediante Resend. ID: %s",
            result.get("id")
        )
        return True

    except Exception:
        logger.exception(
            "No se pudo enviar la notificación mediante Resend."
        )
        return False
