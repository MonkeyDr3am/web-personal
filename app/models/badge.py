"""
Modelo de insignias y certificaciones.
"""

from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class Badge(db.Model):
    """Representa una insignia o certificación."""

    __tablename__ = "badges"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    issuer: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    platform: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    badge_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    image: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    issued_at: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC)
    )

    def __repr__(self) -> str:
        return f"<Badge {self.title}>"
