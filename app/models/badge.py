
"""
Modelo de insignias y certificaciones.
"""

from datetime import datetime, timezone

from app.extensions import db


class Badge(db.Model):
    """Representa una insignia o certificación."""

    __tablename__ = "badges"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)
    issuer = db.Column(db.String(150), nullable=False)
    platform = db.Column(db.String(100), nullable=True)

    badge_url = db.Column(db.String(500), nullable=True)
    image_url = db.Column(db.String(500), nullable=True)

    category = db.Column(db.String(100), nullable=True)

    issued_at = db.Column(db.Date, nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return f"<Badge {self.title}>"
