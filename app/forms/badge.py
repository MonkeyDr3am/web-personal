
"""
Formulario para crear y editar insignias y certificaciones.
"""

from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    StringField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    URL
)

from app.forms.filters import strip_filter


class BadgeForm(FlaskForm):
    """Formulario de gestión de insignias."""

    title = StringField(
        "Nombre de la insignia o certificación",
        filters=[strip_filter],
        validators=[
            DataRequired(
                message="Introduce el nombre de la insignia o certificación."
            ),
            Length(max=200)
        ]
    )

    issuer = StringField(
        "Organización emisora",
        filters=[strip_filter],
        validators=[
            DataRequired(
                message="Introduce la organización emisora."
            ),
            Length(max=150)
        ]
    )

    platform = StringField(
        "Plataforma",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    badge_url = StringField(
        "URL de la insignia o credencial",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=500),
            URL(
                message="Introduce una URL válida.",
                schemes=["http", "https"]
            )
        ]
    )

    image_url = StringField(
        "URL de la imagen",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=500),
            URL(
                message="Introduce una URL válida.",
                schemes=["http", "https"]
            )
        ]
    )

    category = StringField(
        "Categoría",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    issued_at = DateField(
        "Fecha de obtención",
        format="%Y-%m-%d",
        validators=[
            Optional()
        ],
        render_kw={
            "type": "date"
        }
    )

    submit = SubmitField("Guardar insignia")
