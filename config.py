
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
