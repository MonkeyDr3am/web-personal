"""
Modelo de mensajes recibidos mediante el formulario de contacto.
"""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class Message(db.Model):
    """Representa un mensaje enviado desde la página de contacto."""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False
    )

    subject: Mapped[str] = mapped_column(
        String(180),
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Indica si la persona declaró haber leído
    # la política de privacidad.
    privacy_notice_acknowledged: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC)
    )

    # Fecha de cierre de la consulta.
    # Si es None, el mensaje continúa abierto.
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Estado del envío del correo: pending, sent o failed.
    email_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending"
    )

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    def __repr__(self) -> str:
        return f"<Message {self.id}: {self.subject}>"
