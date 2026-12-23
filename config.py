"""
Configuración general de la aplicación.
"""

import os
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")

# Cargar las variables de entorno desde el archivo .env del proyecto.
load_dotenv(Path(BASE_DIR) / ".env")


class Config:
    """Configuración base de Flask."""

    DEBUG = False

    SECRET_KEY = os.getenv("SECRET_KEY")

    # Límite máximo del cuerpo de la petición (64 KB).
    MAX_CONTENT_LENGTH = 64 * 1024

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(INSTANCE_DIR, 'web_personal.db')}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Oculta los valores de los parámetros en logs y excepciones de SQLAlchemy.
    SQLALCHEMY_ENGINE_OPTIONS: ClassVar[dict[str, bool]] = {
        "hide_parameters": True
    }

    # Configuración del servicio de correo Resend.
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    RESEND_SENDER = os.getenv(
        "RESEND_SENDER",
        "onboarding@resend.dev"
    )
    CONTACT_EMAIL = os.getenv("CONTACT_EMAIL")

    # Enlaces a perfiles y repositorios públicos.
    CREDLY_URL = os.getenv("CREDLY_URL")
    GITHUB_REPOSITORY_URL = os.getenv("GITHUB_REPOSITORY_URL")

    # Datos del titular y del sitio para textos legales y de contacto.
    SITE_OWNER_NAME = os.getenv("SITE_OWNER_NAME") or "[NOMBRE Y APELLIDOS]"
    PUBLIC_EMAIL = os.getenv("PUBLIC_EMAIL") or "[CORREO DE CONTACTO]"
    SITE_URL = os.getenv("SITE_URL") or "[URL DEL PORTFOLIO]"

    # Seguridad de las cookies de sesión.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE", "False"
    ).strip().lower() == "true"
    SESSION_COOKIE_SAMESITE = "Lax"

    # Protección CSRF de Flask-WTF.
    WTF_CSRF_ENABLED = True

    # Duración de la sesión permanente.
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # Configuración de Flask-Limiter.
    RATELIMIT_HEADERS_ENABLED = False
    RATELIMIT_STORAGE_URI = os.getenv(
        "RATELIMIT_STORAGE_URI",
        "memory://"
    )

    # Confiar en X-Real-IP únicamente detrás de un proxy de confianza.
    TRUST_X_REAL_IP = os.getenv(
        "TRUST_X_REAL_IP", "False"
    ).strip().lower() == "true"

    # Content Security Policy.
    CSP_REPORT_ONLY = os.getenv(
        "CSP_REPORT_ONLY", "True"
    ).strip().lower() == "true"

    # HTTP Strict Transport Security.
    HSTS_ENABLED = os.getenv(
        "HSTS_ENABLED", "False"
    ).strip().lower() == "true"


class DevelopmentConfig(Config):
    """Configuración para desarrollo."""

    DEBUG = True


class TestingConfig(Config):
    """Configuración específica para las pruebas automatizadas."""

    TESTING = True
    DEBUG = False

    # Base de datos SQLite independiente en memoria.
    SQLALCHEMY_DATABASE_URI = "sqlite://"

    # Clave exclusiva para las pruebas.
    SECRET_KEY = "testing-secret-key-not-for-production"

    # Mantener CSRF activado durante las pruebas.
    WTF_CSRF_ENABLED = True

    # Evitar el envío de correos reales.
    RESEND_API_KEY = None
    CONTACT_EMAIL = None

    # Almacenamiento independiente para los límites de peticiones.
    RATELIMIT_STORAGE_URI = "memory://"

    # No activar cookies seguras en el entorno de pruebas.
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False

    # No confiar en X-Real-IP durante las pruebas
    TRUST_X_REAL_IP = False

    # Content Security Policy.
    CSP_REPORT_ONLY = True

    # HTTP Strict Transport Security.
    HSTS_ENABLED = False
