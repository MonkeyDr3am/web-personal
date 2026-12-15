"""
Formularios de autenticación.
"""

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length

from app.forms.filters import strip_filter
from app.forms.validators import reject_control_characters


class LoginForm(FlaskForm):
    """Formulario de inicio de sesión del administrador."""

    username = StringField(
        "Nombre de usuario",
        filters=[strip_filter],
        validators=[
            DataRequired(message="Introduce tu nombre de usuario."),
            Length(max=80),
            reject_control_characters
        ]
    )

    password = PasswordField(
        "Contraseña",
        validators=[
            DataRequired(message="Introduce tu contraseña.")
        ]
    )

    submit = SubmitField("Iniciar sesión")
