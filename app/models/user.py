"""
Modelo de usuarios con acceso al panel de administración.
"""

from datetime import UTC, datetime

from flask_login import UserMixin
from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(UserMixin, db.Model):
    """Representa una cuenta de usuario administrador."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    username: Mapped[str] = mapped_column(
        String(80),
        unique=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(256),
        nullable=False
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC)
    )

    @property
    def is_active(self) -> bool:  # type: ignore[reportIncompatibleMethodOverride]
        """Indica si la cuenta puede iniciar sesión."""
        return self.active

    def set_password(self, password: str) -> None:
        """Genera y almacena un hash seguro de la contraseña."""
        self.password_hash = generate_password_hash(
            password,
            method="scrypt:32768:8:1",
            salt_length=16
        )

    def check_password(self, password: str) -> bool:
        """Comprueba una contraseña frente al hash almacenado."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username}>"
