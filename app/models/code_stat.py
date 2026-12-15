"""
Modelo de estadísticas del código fuente.
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class CodeStat(db.Model):
    """Almacena las estadísticas de código por lenguaje."""

    __tablename__ = "code_stats"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    # Tamaño en bytes según GitHub Linguist.
    bytes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    # Líneas de código efectivas, incluyendo las pruebas.
    sloc: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    # Parte de SLOC que corresponde a los archivos de pruebas.
    test_sloc: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    # Color asociado al lenguaje.
    color: Mapped[str | None] = mapped_column(
        String(7),
        nullable=True
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC)
    )

    def __repr__(self) -> str:
        return f"<CodeStat {self.name}>"
