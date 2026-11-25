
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


class ProjectForm(FlaskForm):
    """Formulario de gestión de proyectos."""

    title = StringField(
        "Título del proyecto",
        validators=[
            DataRequired(message="Introduce el título del proyecto."),
            Length(max=150)
        ]
    )

    description = TextAreaField(
        "Descripción",
        validators=[
            DataRequired(message="Introduce una descripción."),
        ]
    )

    technologies = StringField(
        "Tecnologías",
        description="Separa las tecnologías mediante comas.",
        validators=[
            Optional(),
            Length(max=500)
        ]
    )

    github_url = StringField(
        "URL de GitHub",
        validators=[
            Optional(),
            Length(max=500),
            URL(message="Introduce una URL válida.")
        ]
    )

    demo_url = StringField(
        "URL de demostración",
        validators=[
            Optional(),
            Length(max=500),
            URL(message="Introduce una URL válida.")
        ]
    )

    image = StringField(
        "Imagen del proyecto",
        validators=[
            Optional(),
            Length(max=255)
        ]
    )

    category = StringField(
        "Categoría",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    featured = BooleanField(
        "Destacar este proyecto"
    )

    submit = SubmitField("Guardar proyecto")
