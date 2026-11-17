
"""
Modelo de proyectos del portfolio.
"""

from datetime import datetime, timezone

from app.extensions import db


class Project(db.Model):
    """Representa un proyecto publicado en el portfolio."""

    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)

    # Lista de tecnologías utilizadas en el proyecto.
    technologies = db.Column(db.JSON, nullable=False, default=list)

    github_url = db.Column(db.String(500), nullable=True)
    demo_url = db.Column(db.String(500), nullable=True)

    image = db.Column(db.String(255), nullable=True)
    category = db.Column(db.String(100), nullable=True)

    featured = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return f"<Project {self.title}>"
