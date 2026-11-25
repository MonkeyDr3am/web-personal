
"""
Configuración general de la aplicación.
"""

import os


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")


class Config:
    """Configuración base de Flask."""

    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(INSTANCE_DIR, 'web_personal.db')}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración del servicio de correo Resend.
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    RESEND_SENDER = os.getenv(
        "RESEND_SENDER",
        "onboarding@resend.dev"
    )
    CONTACT_EMAIL = os.getenv("CONTACT_EMAIL")

    # Seguridad de las cookies de sesión.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Protección CSRF de Flask-WTF.
    WTF_CSRF_ENABLED = True

    # Duración de la sesión permanente.
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
