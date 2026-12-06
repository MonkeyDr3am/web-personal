
"""
Configuración y fixtures comunes para las pruebas automatizadas.
"""

import pytest

from app import create_app
from app.extensions import db
from app.models import User
from config import TestingConfig


@pytest.fixture
def app():
    """
    Crea una instancia de la aplicación con configuración de pruebas.

    Cada test tendrá su propia aplicación y base de datos.
    """

    app = create_app(TestingConfig)

    with app.app_context():
        # Crear las tablas de la base de datos de pruebas.
        db.create_all()

        yield app

        # Limpiar la sesión y eliminar las tablas.
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """
    Proporciona un cliente HTTP para realizar peticiones a Flask.
    """

    return app.test_client()


@pytest.fixture
def runner(app):
    """
    Proporciona un cliente para probar comandos de Flask.
    """

    return app.test_cli_runner()


@pytest.fixture
def database(app):
    """
    Proporciona acceso a SQLAlchemy dentro del contexto de la aplicación.
    """

    with app.app_context():
        yield db


@pytest.fixture
def admin_user(app):
    """
    Crea un usuario administrador para las pruebas.
    """

    with app.app_context():
        user = User(username="test_admin", active=True)
        user.set_password("TestPassword123!")

        db.session.add(user)
        db.session.commit()

        return user.id


@pytest.fixture
def authenticated_client(client, admin_user):
    """
    Proporciona un cliente con una sesión de administrador iniciada.
    """

    with client.session_transaction() as session:
        session["_user_id"] = str(admin_user)
        session["_fresh"] = True

    return client


@pytest.fixture
def frozen_time(monkeypatch):
    """
    Congela el reloj del módulo de administración
    en una fecha fija para las pruebas.
    """

    from datetime import datetime, timezone

    fixed_datetime = datetime(
        2026, 12, 6, 12, 0,
        tzinfo=timezone.utc
    )

    class FrozenDateTime(datetime):

        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return fixed_datetime.replace(tzinfo=None)

            return fixed_datetime.astimezone(tz)

    monkeypatch.setattr(
        "app.routes.admin.datetime",
        FrozenDateTime
    )

    return fixed_datetime
