"""
Configuración y fixtures comunes para las pruebas automatizadas.
"""

from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from flask import Flask, session
from flask.testing import FlaskClient, FlaskCliRunner
from flask_login import login_user
from flask_sqlalchemy import SQLAlchemy

from app import create_app
from app.extensions import db
from app.models import User
from config import TestingConfig


@pytest.fixture
def app() -> Generator[Flask, None, None]:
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
def client(app: Flask) -> FlaskClient:
    """
    Proporciona un cliente HTTP para realizar peticiones a Flask.
    """

    return app.test_client()


@pytest.fixture
def runner(app: Flask) -> FlaskCliRunner:
    """
    Proporciona un cliente para probar comandos de Flask.
    """

    return app.test_cli_runner()


@pytest.fixture
def database(app: Flask) -> Generator[SQLAlchemy, None, None]:
    """
    Proporciona acceso a SQLAlchemy dentro del contexto de la aplicación.
    """

    with app.app_context():
        yield db


@pytest.fixture
def admin_user(app: Flask) -> int:
    """
    Crea un usuario administrador para las pruebas.
    """

    with app.app_context():
        user = User(username="test_admin", active=True)  # pyright: ignore[reportCallIssue]
        user.set_password("TestPassword123!")

        db.session.add(user)
        db.session.commit()

        return user.id


@pytest.fixture
def authenticated_client(app: Flask, client: FlaskClient, admin_user: int) -> FlaskClient:
    """
    Proporciona un cliente con una sesión de administrador iniciada.
    """

    # Crear la sesión dentro de un contexto de petición.
    # Se utiliza el entorno del cliente para que la identificación
    # de Flask-Login coincida con la de sus peticiones posteriores.
    with app.test_request_context(
        environ_overrides=client.environ_base.copy()
    ):
        user = db.session.get(User, admin_user)

        assert user is not None
        assert login_user(user)

        # Guardar los datos generados por Flask-Login.
        session_data = dict(session)

    # Transferir la sesión al cliente de pruebas.
    with client.session_transaction() as client_session:
        client_session.update(session_data)

    return client


@pytest.fixture
def frozen_time(monkeypatch: pytest.MonkeyPatch) -> datetime:
    """
    Congela el reloj del módulo de administración
    en una fecha fija para las pruebas.
    """

    fixed_datetime = datetime(
        2026, 12, 6, 12, 0,
        tzinfo=UTC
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
