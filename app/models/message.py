
"""
Modelo de mensajes recibidos mediante el formulario de contacto.
"""

from datetime import datetime, timezone

from app.extensions import db


class Message(db.Model):
    """Representa un mensaje enviado desde la página de contacto."""

    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    # Fecha de cierre de la consulta.
    # Si es None, el mensaje continúa abierto.
    closed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    # Estado del envío del correo: pending, sent o failed.
    email_status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    is_read = db.Column(db.Boolean, nullable=False, default=False)

    def __repr__(self):
        return f"<Message {self.id}: {self.subject}>"
