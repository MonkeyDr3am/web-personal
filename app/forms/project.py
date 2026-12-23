"""
Formulario para crear y editar proyectos.
"""

from flask_wtf import FlaskForm
from wtforms import BooleanField, StringField, SubmitField, TextAreaField
from wtforms.validators import URL, DataRequired, Length, Optional

from app.forms.filters import strip_filter
from app.forms.validators import reject_control_characters, validate_local_image_path


def validate_project_image(form, field) -> None:
    """
    Comprueba que la imagen sea una ruta relativa válida
    dentro de app/static/img/projects/.
    """

    validate_local_image_path(
        form,
        field,
        prefix="img/projects/"
    )


class ProjectForm(FlaskForm):
    """Formulario de gestión de proyectos."""

    title = StringField(
        "Título del proyecto",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce el título del proyecto."),
            Length(max=150),
            reject_control_characters
        ]
    )

    description = TextAreaField(
        "Descripción",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce una descripción."),
        ]
    )

    technologies = StringField(
        "Tecnologías",
        filters=[strip_filter],
        description="Separa las tecnologías mediante comas.",
        validators=[
            Optional(),
            Length(max=500),
            reject_control_characters
        ]
    )

    github_url = StringField(
        "URL de GitHub",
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

    demo_url = StringField(
        "URL de demostración",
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
        "Imagen del proyecto",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=255),
            reject_control_characters,
            validate_project_image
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

    featured = BooleanField(
        "Destacar este proyecto"
    )

    submit = SubmitField("Guardar proyecto")
