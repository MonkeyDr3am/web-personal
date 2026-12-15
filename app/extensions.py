"""
Extensiones utilizadas por la aplicación Flask.
"""

import ipaddress

from flask import current_app, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()


def get_client_ip() -> str:
    """
    Obtiene la dirección IP del visitante.

    Solo confía en X-Real-IP cuando se ha habilitado
    expresamente para un proxy de confianza.
    """

    if current_app.config.get("TRUST_X_REAL_IP", False):
        forwarded_ip = request.headers.get("X-Real-IP", "").strip()

        try:
            return str(ipaddress.ip_address(forwarded_ip))
        except ValueError:
            pass

    return get_remote_address()


limiter = Limiter(
    key_func=get_client_ip,
    default_limits=[]
)
