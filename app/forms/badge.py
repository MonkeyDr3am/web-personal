"""
Formulario para crear y editar insignias y certificaciones.
"""

from flask_wtf import FlaskForm
from wtforms import DateField, StringField, SubmitField
from wtforms.validators import URL, DataRequired, Length, Optional

from app.forms.filters import strip_filter
from app.forms.validators import reject_control_characters, validate_local_image_path


def validate_badge_image(form, field) -> None:
    """
    Comprueba que la imagen sea una ruta relativa válida
    dentro de app/static/img/badges/.
    """

    validate_local_image_path(
        form,
        field,
        prefix="img/badges/"
    )


class BadgeForm(FlaskForm):
    """Formulario de gestión de insignias."""

    title = StringField(
        "Nombre de la insignia o certificación",
        filters=[strip_filter],
        validators=[
            DataRequired(
                message="Introduce el nombre de la insignia o certificación."
            ),
            Length(max=200),
            reject_control_characters
        ]
    )

    issuer = StringField(
        "Organización emisora",
        filters=[strip_filter],
        validators=[
            DataRequired(
                message="Introduce la organización emisora."
            ),
            Length(max=150),
            reject_control_characters
        ]
    )

    platform = StringField(
        "Plataforma",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=100),
            reject_control_characters
        ]
    )

    badge_url = StringField(
        "URL de la insignia o credencial",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=500),
            reject_control_characters,
            URL(
                message="Introduce una URL válida.",
                schemes=["http", "https"]  # pyright: ignore[reportCallIssue]
            )
        ]
    )

    image = StringField(
        "Imagen de la insignia",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=255),
            reject_control_characters,
            validate_badge_image
        ]
    )

    category = StringField(
        "Categoría",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=100),
            reject_control_characters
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
