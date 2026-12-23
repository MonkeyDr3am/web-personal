"""
Formulario público de contacto.
"""

from flask_wtf import FlaskForm
from wtforms import BooleanField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length

from app.forms.filters import strip_filter
from app.forms.validators import reject_control_characters


class ContactForm(FlaskForm):
    """Formulario para enviar mensajes desde la web."""

    name = StringField(
        "Nombre",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce tu nombre."),
            Length(max=100),
            reject_control_characters
        ]
    )

    email = StringField(
        "Correo electrónico",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce tu correo electrónico."),
            Email(message="Introduce una dirección de correo válida."),
            Length(max=254),
            reject_control_characters
        ]
    )

    subject = StringField(
        "Asunto",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce el asunto del mensaje."),
            Length(max=180),
            reject_control_characters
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

    privacy_notice_acknowledged = BooleanField(
        "He leído la Política de privacidad."
    )

    submit = SubmitField("Enviar mensaje")
