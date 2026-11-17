
"""
Formularios de autenticación.
"""

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):
    """Formulario de inicio de sesión del administrador."""

    username = StringField(
        "Nombre de usuario",
        validators=[
            DataRequired(message="Introduce tu nombre de usuario."),
            Length(max=80)
        ]
    )

    password = PasswordField(
        "Contraseña",
        validators=[
            DataRequired(message="Introduce tu contraseña.")
        ]
    )

    submit = SubmitField("Iniciar sesión")
