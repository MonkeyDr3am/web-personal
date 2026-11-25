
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


class ContactForm(FlaskForm):
    """Formulario para enviar mensajes desde la web."""

    name = StringField(
        "Nombre",
        validators=[
            DataRequired(message="Introduce tu nombre."),
            Length(max=100)
        ]
    )

    email = StringField(
        "Correo electrónico",
        validators=[
            DataRequired(message="Introduce tu correo electrónico."),
            Email(message="Introduce una dirección de correo válida."),
            Length(max=254)
        ]
    )

    subject = StringField(
        "Asunto",
        validators=[
            DataRequired(message="Introduce el asunto del mensaje."),
            Length(max=180)
        ]
    )

    message = TextAreaField(
        "Mensaje",
        validators=[
            DataRequired(message="Escribe un mensaje."),
            Length(max=10000)
        ]
    )

    submit = SubmitField("Enviar mensaje")
