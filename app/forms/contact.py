
"""
Formulario público de contacto.
"""

from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length
)

from app.forms.filters import strip_filter


class ContactForm(FlaskForm):
    """Formulario para enviar mensajes desde la web."""

    name = StringField(
        "Nombre",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce tu nombre."),
            Length(max=100)
        ]
    )

    email = StringField(
        "Correo electrónico",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce tu correo electrónico."),
            Email(message="Introduce una dirección de correo válida."),
            Length(max=254)
        ]
    )

    subject = StringField(
        "Asunto",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce el asunto del mensaje."),
            Length(max=180)
        ]
    )

    message = TextAreaField(
        "Mensaje",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Escribe un mensaje."),
            Length(max=10000)
        ]
    )

    submit = SubmitField("Enviar mensaje")
