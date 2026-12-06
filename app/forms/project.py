
"""
Formulario para crear y editar proyectos.
"""

import re
from pathlib import PurePosixPath

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    StringField,
    TextAreaField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    URL,
    ValidationError
)

from app.forms.filters import strip_filter


def validate_project_image(form, field):
    """
    Comprueba que la imagen sea una ruta relativa válida
    dentro de app/static/img/projects/.
    """

    value = field.data

    # El campo es opcional.
    if not value:
        return

    prefix = "img/projects/"

    if not value.startswith(prefix) or "\\" in value:
        raise ValidationError(
            "La imagen debe ser una ruta relativa dentro de img/projects/."
        )

    filename = value[len(prefix):]

    # Solo se permite un nombre de archivo, sin subdirectorios
    # ni segmentos que puedan modificar la ruta.
    if (
        not filename
        or "/" in filename
        or filename in {".", ".."}
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", filename)
    ):
        raise ValidationError(
            "Introduce una ruta de imagen válida dentro de img/projects/."
        )

    # Comprobamos que el archivo tenga una extensión de imagen admitida.
    allowed_extensions = {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".avif"
    }

    extension = PurePosixPath(filename).suffix.lower()

    if extension not in allowed_extensions:
        raise ValidationError(
            "La imagen debe tener un formato válido: "
            "PNG, JPG, JPEG, WEBP, GIF o AVIF."
        )


class ProjectForm(FlaskForm):
    """Formulario de gestión de proyectos."""

    title = StringField(
        "Título del proyecto",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce el título del proyecto."),
            Length(max=150)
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
            Length(max=500)
        ]
    )

    github_url = StringField(
        "URL de GitHub",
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

    demo_url = StringField(
        "URL de demostración",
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

    image = StringField(
        "Imagen del proyecto",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=255),
            validate_project_image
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

    featured = BooleanField(
        "Destacar este proyecto"
    )

    submit = SubmitField("Guardar proyecto")
