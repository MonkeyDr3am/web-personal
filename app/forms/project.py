
"""
Formulario para crear y editar proyectos.
"""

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
    URL
)

from app.forms.filters import strip_filter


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
            URL(message="Introduce una URL válida.")
        ]
    )

    demo_url = StringField(
        "URL de demostración",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=500),
            URL(message="Introduce una URL válida.")
        ]
    )

    image = StringField(
        "Imagen del proyecto",
        filters=[strip_filter],
        validators=[
            Optional(),
            Length(max=255)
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
