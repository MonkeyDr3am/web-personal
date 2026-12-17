"""
Pruebas de autenticación y gestión del panel de administración.
"""

import re
from datetime import UTC, datetime, timedelta

import pytest
from bs4 import BeautifulSoup
from flask import Flask
from flask.testing import FlaskClient, FlaskCliRunner
from flask_sqlalchemy import SQLAlchemy

from app.models import Message, User
from app.routes import admin as admin_routes
from app.routes.admin import (
    add_calendar_months,
    get_message_retention_info,
    is_safe_redirect,
)


def get_csrf_token(client: FlaskClient, url: str) -> str:
    """
    Obtiene el token CSRF de un formulario HTML.

    Mantiene activa la protección CSRF durante las pruebas.
    """

    response = client.get(url)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        html
    )

    assert match is not None, (
        f"No se ha encontrado el token CSRF en {url}."
    )

    return match.group(1)


def create_sample_message(database: SQLAlchemy, **overrides) -> int:
    """
    Crea un mensaje de contacto de ejemplo en la base de datos.
    """

    data = {
        "name": "Usuario de prueba",
        "email": "usuario@example.com",
        "subject": "Asunto de prueba",
        "message": "Contenido del mensaje de prueba."
    }

    data.update(overrides)

    message = Message(**data)

    database.session.add(message)
    database.session.commit()

    return message.id


def force_commit_failure(monkeypatch: pytest.MonkeyPatch, database: SQLAlchemy) -> None:
    """
    Simula un error al confirmar una transacción
    en la base de datos.
    """

    session = database.session()

    def fail_commit():
        raise RuntimeError("Error simulado al guardar.")

    monkeypatch.setattr(session, "commit", fail_commit)


def get_message_row(html, subject):
    """
    Obtiene el HTML de la fila de una consulta concreta
    del listado administrativo.
    """

    soup = BeautifulSoup(html, "html.parser")

    for row in soup.select("tr.admin-message-row"):
        if subject in row.get_text(" ", strip=True):
            return row

    return None


# ============================================================
# REPRESENTACIÓN DE USUARIOS
# ============================================================

def test_user_repr() -> None:
    """Comprueba la representación textual de User."""

    user = User(username="test_admin") # pyright: ignore[reportCallIssue]

    assert repr(user) == "<User test_admin>"


# ============================================================
# MODELO DE USUARIO Y CONTRASEÑAS
# ============================================================

def test_user_password_is_stored_as_hash(admin_user: int, database: SQLAlchemy) -> None:
    """
    Comprueba que la contraseña no se almacena en texto plano.
    """

    user = database.session.get(User, admin_user)

    assert user is not None
    assert user.password_hash != "TestPassword123!"
    assert user.check_password("TestPassword123!")


def test_user_rejects_incorrect_password(admin_user: int, database: SQLAlchemy) -> None:
    """
    Comprueba que el modelo rechaza una contraseña incorrecta.
    """

    user = database.session.get(User, admin_user)

    assert user is not None
    assert not user.check_password("WrongPassword123!")


def test_inactive_user_is_not_active(database: SQLAlchemy) -> None:
    """
    Comprueba que una cuenta desactivada no se considera activa.
    """

    user = User(
        username="inactive_user", # pyright: ignore[reportCallIssue]
        active=False # pyright: ignore[reportCallIssue]
    )
    user.set_password("TestPassword123!")

    database.session.add(user)
    database.session.commit()

    assert user.is_active is False


# ============================================================
# INICIO DE SESIÓN
# ============================================================

def test_admin_login_page_returns_200(client: FlaskClient) -> None:
    """
    Comprueba que se puede acceder a la página de inicio de sesión.
    """

    response = client.get("/admin/login")

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_admin_login_with_valid_credentials(
    client: FlaskClient,
    admin_user: int,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede iniciar sesión
    con sus credenciales correctas.
    """

    user = database.session.get(User, admin_user)

    assert user is not None

    csrf_token = get_csrf_token(client, "/admin/login")

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": user.username,
            "password": "TestPassword123!",
            "submit": "Iniciar sesión"
        }
    )

    assert response.status_code == 302
    assert "/admin" in response.headers["Location"]

    dashboard_response = client.get("/admin/")

    assert dashboard_response.status_code == 200


def test_authenticated_user_is_redirected_from_login(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que los usuarios autenticados son redirigidos
    al panel de administración al acceder al login.
    """

    response = authenticated_client.get("/admin/login")

    assert response.status_code == 302
    assert response.location.endswith("/admin/")


def test_admin_login_rejects_invalid_credentials(
    client: FlaskClient,
    admin_user: int,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que no se permite iniciar sesión con
    un nombre de usuario o contraseña incorrectos.
    """

    dummy_hash_calls = []
    user_password_calls = []

    original_check_password_hash = admin_routes.check_password_hash
    original_user_check_password = User.check_password

    def track_dummy_hash(hash_value, password):
        dummy_hash_calls.append(hash_value)
        return original_check_password_hash(hash_value, password)

    def track_user_password(self, password):
        user_password_calls.append(self.id)
        return original_user_check_password(self, password)

    monkeypatch.setattr(
        admin_routes,
        "check_password_hash",
        track_dummy_hash
    )

    monkeypatch.setattr(
        User,
        "check_password",
        track_user_password
    )

    user = database.session.get(User, admin_user)

    assert user is not None

    csrf_token = get_csrf_token(client, "/admin/login")

    invalid_username_response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": "usuario_inexistente",
            "password": "TestPassword123!"
        }
    )

    assert invalid_username_response.status_code == 200

    assert dummy_hash_calls == [
        admin_routes.DUMMY_PASSWORD_HASH
    ]

    assert user_password_calls == []

    assert (
        b"Nombre de usuario o contrase\xc3\xb1a incorrectos."
        in invalid_username_response.data
    )

    # Reiniciar los registros antes de probar el usuario existente.
    dummy_hash_calls.clear()
    user_password_calls.clear()

    invalid_password_response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": user.username,
            "password": "WrongPassword123!"
        }
    )

    assert invalid_password_response.status_code == 200

    assert user_password_calls == [admin_user]
    assert dummy_hash_calls == []

    assert (
        b"Nombre de usuario o contrase\xc3\xb1a incorrectos."
        in invalid_password_response.data
    )

    dashboard_response = client.get("/admin/")

    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_login_rejects_inactive_user(
    client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que una cuenta desactivada no puede iniciar sesión.
    """

    user = User(
        username="inactive_user", # pyright: ignore[reportCallIssue]
        active=False # pyright: ignore[reportCallIssue]
    )
    user.set_password("TestPassword123!")

    database.session.add(user)
    database.session.commit()

    password_calls = []

    original_check_password = User.check_password

    def track_password_check(self, password):
        password_calls.append(self.id)
        return original_check_password(self, password)

    monkeypatch.setattr(
        User,
        "check_password",
        track_password_check
    )

    csrf_token = get_csrf_token(client, "/admin/login")

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": "inactive_user",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200
    assert password_calls == [user.id]

    assert (
        b"Nombre de usuario o contrase\xc3\xb1a incorrectos."
        in response.data
    )

    dashboard_response = client.get("/admin/")

    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_login_rejects_missing_csrf_token(
    client: FlaskClient,
    admin_user: int,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el formulario de inicio de sesión
    rechaza las peticiones sin token CSRF.
    """

    user = database.session.get(User, admin_user)

    assert user is not None

    response = client.post(
        "/admin/login",
        data={
            "username": user.username,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400


def test_admin_login_rejects_invalid_csrf_token(
    client: FlaskClient,
    admin_user: int,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el formulario de inicio de sesión
    rechaza las peticiones con un token CSRF incorrecto.
    """

    user = database.session.get(User, admin_user)

    assert user is not None

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": "token-invalido",
            "username": user.username,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("username", "admin\nBcc: atacante@example.com"),
        ("username", "admin\r\nBcc: atacante@example.com"),
        ("username", "admin\tusuario")
    ]
)
def test_admin_login_rejects_control_characters(
    client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que se rechazan caracteres de control
    en el nombre de usuario del formulario de acceso.
    """

    csrf_token = get_csrf_token(client, "/admin/login")

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            field: value,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200
    assert b"El campo contiene caracteres no permitidos." in response.data


# ============================================================
# CIERRE DE SESIÓN
# ============================================================

def test_admin_logout(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador puede cerrar sesión.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/"
    )

    response = authenticated_client.post(
        "/admin/logout",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    dashboard_response = authenticated_client.get("/admin/")

    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_logout_rejects_get_request(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que el cierre de sesión no se puede realizar
    mediante una petición GET.
    """

    response = authenticated_client.get("/admin/logout")

    assert response.status_code == 405


# ============================================================
# PROTECCIÓN DE LAS RUTAS ADMINISTRATIVAS
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/",
        "/admin/projects",
        "/admin/projects/new",
        "/admin/projects/999999/edit",
        "/admin/badges",
        "/admin/badges/new",
        "/admin/badges/999999/edit",
        "/admin/messages",
        "/admin/messages/999999"
    ]
)
def test_admin_routes_require_authentication(
    client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que las principales rutas administrativas
    requieren una sesión autenticada.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_dashboard(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador autenticado
    puede acceder al dashboard.
    """

    response = authenticated_client.get("/admin/")

    assert response.status_code == 200


# ============================================================
# DASHBOARD Y CONTADORES DE MENSAJES
# ============================================================

def test_dashboard_displays_message_counts(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el dashboard se muestra correctamente
    cuando existen mensajes leídos y no leídos.
    """

    create_sample_message(
        database,
        subject="Mensaje no leído",
        is_read=False
    )

    create_sample_message(
        database,
        subject="Mensaje leído",
        is_read=True
    )

    response = authenticated_client.get("/admin/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert re.search(
        r"Total de mensajes:\s*<strong>\s*2\s*</strong>",
        html
    )

    assert re.search(
        r"Sin leer:\s*<strong>\s*1\s*</strong>",
        html
    )


@pytest.mark.usefixtures("database")
def test_dashboard_without_messages(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que el dashboard funciona cuando
    todavía no existen mensajes de contacto.
    """

    response = authenticated_client.get("/admin/")

    assert response.status_code == 200
    assert Message.query.count() == 0


# ============================================================
# LISTADO Y CONSULTA DE MENSAJES
# ============================================================

def test_admin_messages_list_displays_messages(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el administrador puede consultar
    los mensajes recibidos.
    """

    create_sample_message(
        database,
        subject="Primer mensaje"
    )

    create_sample_message(
        database,
        subject="Segundo mensaje"
    )

    response = authenticated_client.get("/admin/messages")

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Primer mensaje" in html
    assert "Segundo mensaje" in html


def test_admin_can_view_message_details(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el administrador puede consultar
    los detalles de un mensaje.
    """

    message_id = create_sample_message(
        database,
        subject="Mensaje para consultar"
    )

    response = authenticated_client.get(
        f"/admin/messages/{message_id}"
    )

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Usuario de prueba" in html
    assert "usuario@example.com" in html
    assert "Mensaje para consultar" in html
    assert "Contenido del mensaje de prueba." in html


# ============================================================
# MARCAR MENSAJES COMO LEÍDOS Y NO LEÍDOS
# ============================================================

def test_admin_can_mark_message_as_read(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede marcar
    un mensaje como leído.
    """

    message_id = create_sample_message(
        database,
        is_read=False
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-read",
        data={
            "csrf_token": csrf_token
        }
    )

    message = database.session.get(Message, message_id)

    assert response.status_code == 302
    assert message is not None
    assert message.is_read is True


def test_admin_can_mark_message_as_unread(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede volver
    a marcar como no leído un mensaje.
    """

    message_id = create_sample_message(
        database,
        is_read=True
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-read",
        data={
            "csrf_token": csrf_token
        }
    )

    message = database.session.get(Message, message_id)

    assert response.status_code == 302
    assert message is not None
    assert message.is_read is False


# ============================================================
# ELIMINACIÓN DE MENSAJES
# ============================================================

def test_admin_can_delete_message(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede eliminar
    un mensaje de contacto.
    """

    message_id = create_sample_message(database)

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    message = database.session.get(Message, message_id)

    assert response.status_code == 302
    assert message is None
    assert Message.query.count() == 0


# ============================================================
# RECURSOS INEXISTENTES
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/messages/999999",
        "/admin/messages/999999/toggle-read",
        "/admin/messages/999999/delete"
    ]
)
def test_nonexistent_message_returns_404(
    authenticated_client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que se obtiene un error 404 al intentar
    consultar o modificar un mensaje inexistente.
    """

    if route.endswith(("/toggle-read", "/delete")):
        csrf_token = get_csrf_token(
            authenticated_client,
            "/admin/messages"
        )

        response = authenticated_client.post(
            route,
            data={
                "csrf_token": csrf_token
            }
        )
    else:
        response = authenticated_client.get(route)

    assert response.status_code == 404


# ============================================================
# COMANDO DE CREACIÓN DEL ADMINISTRADOR
# ============================================================

@pytest.mark.usefixtures("database")
def test_create_admin_command_creates_user(runner: FlaskCliRunner) -> None:
    """
    Comprueba que el comando create-admin crea
    correctamente una cuenta de administrador.
    """

    result = runner.invoke(
        args=["create-admin"],
        input=(
            "nuevo_admin\n"
            "NuevaPassword123!\n"
            "NuevaPassword123!\n"
        )
    )

    user = User.query.filter_by(
        username="nuevo_admin"
    ).first()

    assert result.exit_code == 0
    assert user is not None
    assert user.active is True
    assert user.check_password("NuevaPassword123!")
    assert "se ha creado correctamente" in result.output


@pytest.mark.usefixtures("admin_user", "database")
def test_create_admin_command_prevents_duplicate_users(runner: FlaskCliRunner) -> None:
    """
    Comprueba que el comando impide crear otra cuenta
    cuando ya existe un administrador.
    """

    result = runner.invoke(
        args=["create-admin"]
    )

    assert result.exit_code == 0
    assert User.query.count() == 1
    assert "Ya existe una cuenta de usuario" in result.output


@pytest.mark.usefixtures("database")
def test_create_admin_command_rejects_short_password(runner: FlaskCliRunner) -> None:
    """
    Comprueba que el comando rechaza contraseñas
    con menos de doce caracteres.
    """

    result = runner.invoke(
        args=["create-admin"],
        input=(
            "nuevo_admin\n"
            "corta123\n"
            "corta123\n"
        )
    )

    assert result.exit_code != 0
    assert User.query.count() == 0
    assert "al menos 12 caracteres" in result.output


@pytest.mark.usefixtures("database")
def test_create_admin_command_rejects_long_username(runner: FlaskCliRunner) -> None:
    """
    Comprueba que el comando rechaza nombres de usuario
    que superan los 80 caracteres.
    """

    username = "a" * 81

    result = runner.invoke(
        args=["create-admin"],
        input=f"{username}\n"
    )

    assert result.exit_code != 0
    assert User.query.count() == 0
    assert "entre 1 y 80 caracteres" in result.output


def test_create_admin_command_rejects_duplicate_username(
    runner: FlaskCliRunner,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el comando rechaza un nombre de usuario
    que se registra mientras se está ejecutando el comando.
    """

    def create_user_during_prompt(*_args, **_kwargs):
        user = User(
            username="nuevo_admin", # pyright: ignore[reportCallIssue]
            active=True # pyright: ignore[reportCallIssue]
        )
        user.set_password("OtraPassword123!")

        database.session.add(user)
        database.session.commit()

        return "nuevo_admin"

    monkeypatch.setattr(
        "app.commands.click.prompt",
        create_user_during_prompt
    )

    result = runner.invoke(
        args=["create-admin"]
    )

    assert result.exit_code != 0
    assert User.query.count() == 1
    assert "Ese nombre de usuario ya está registrado" in result.output


def test_create_admin_command_handles_database_error(
    runner: FlaskCliRunner,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el comando gestiona correctamente
    un error al guardar la cuenta de administración.
    """

    force_commit_failure(monkeypatch, database)

    result = runner.invoke(
        args=["create-admin"],
        input=(
            "nuevo_admin\n"
            "NuevaPassword123!\n"
            "NuevaPassword123!\n"
        )
    )

    assert result.exit_code != 0
    assert User.query.count() == 0
    assert "Se ha producido un error al crear el usuario" in result.output


# ============================================================
# SEGURIDAD DEL PANEL DE ADMINISTRACIÓN
# ============================================================

@pytest.mark.parametrize(
    "csrf_token",
    [
        None,
        "token-invalido"
    ],
    ids=[
        "sin-token",
        "token-invalido"
    ]
)
def test_admin_logout_rejects_invalid_csrf(
    authenticated_client: FlaskClient,
    csrf_token: str | None
) -> None:
    """
    Comprueba que cerrar sesión requiere un token CSRF válido.
    """

    data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        "/admin/logout",
        data=data
    )

    assert response.status_code == 400

    # La sesión debe seguir activa si el cierre ha sido rechazado.
    dashboard_response = authenticated_client.get("/admin/")

    assert dashboard_response.status_code == 200


@pytest.mark.parametrize(
    "csrf_token",
    [
        None,
        "token-invalido"
    ],
    ids=[
        "sin-token",
        "token-invalido"
    ]
)
@pytest.mark.parametrize(
    "operation",
    [
        "toggle-read",
        "delete"
    ]
)
def test_admin_message_mutations_reject_invalid_csrf(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    operation: str,
    csrf_token: str | None
) -> None:
    """
    Comprueba que modificar y eliminar mensajes requiere
    un token CSRF válido.
    """

    message_id = create_sample_message(
        database,
        is_read=False
    )

    if operation == "toggle-read":
        url = f"/admin/messages/{message_id}/toggle-read"
    else:
        url = f"/admin/messages/{message_id}/delete"

    data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        url,
        data=data
    )

    message = database.session.get(Message, message_id)

    assert response.status_code == 400
    assert message is not None
    assert message.is_read is False
    assert Message.query.count() == 1


def test_admin_escapes_xss_when_displaying_messages(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que los datos de los mensajes se almacenan
    sin modificar, pero se muestran escapados en HTML.
    """

    payload = "<script>alert(1)</script>"

    message_id = create_sample_message(
        database,
        name=payload,
        subject=payload,
        message=payload
    )

    message = database.session.get(Message, message_id)

    assert message is not None
    assert message.name == payload
    assert message.subject == payload
    assert message.message == payload

    list_response = authenticated_client.get("/admin/messages")

    detail_response = authenticated_client.get(
        f"/admin/messages/{message_id}"
    )

    escaped_payload = (
        "&lt;script&gt;alert(1)&lt;/script&gt;"
    )

    for page_response in (
        list_response,
        detail_response
    ):
        html = page_response.get_data(as_text=True)

        assert page_response.status_code == 200
        assert escaped_payload in html
        assert payload not in html


# ============================================================
# LIMITACIÓN DE INTENTOS DE INICIO DE SESIÓN
# ============================================================

def test_admin_login_page_does_not_consume_rate_limit(client: FlaskClient) -> None:
    """
    Comprueba que visitar la página de inicio de sesión
    no consume los intentos permitidos.
    """

    for _ in range(10):
        response = client.get("/admin/login")

        assert response.status_code == 200


def test_admin_login_rate_limit_blocks_sixth_attempt(client: FlaskClient) -> None:
    """
    Comprueba que se permiten cinco intentos de inicio
    de sesión por minuto y se bloquea el sexto.
    """

    csrf_token = get_csrf_token(
        client,
        "/admin/login"
    )

    for _ in range(5):
        response = client.post(
            "/admin/login",
            data={
                "csrf_token": csrf_token,
                "username": "usuario_inexistente",
                "password": "ContraseñaIncorrecta123!"
            }
        )

        assert response.status_code == 200

    response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": "usuario_inexistente",
            "password": "ContraseñaIncorrecta123!"
        }
    )

    assert response.status_code == 429


# ============================================================
# VALIDACIÓN DE REDIRECCIONES
# ============================================================

@pytest.mark.usefixtures("admin_user")
def test_admin_login_allows_safe_next_redirect(client: FlaskClient) -> None:
    """
    Comprueba que el inicio de sesión permite redirigir
    a una página interna indicada mediante next.
    """

    csrf_token = get_csrf_token(
        client,
        "/admin/login?next=/admin/projects"
    )

    response = client.post(
        "/admin/login?next=/admin/projects",
        data={
            "csrf_token": csrf_token,
            "username": "test_admin",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/projects")


def test_is_safe_redirect_rejects_empty_target(app: Flask) -> None:
    """Comprueba que se rechazan los destinos de redirección vacíos."""

    with app.test_request_context():
        assert is_safe_redirect("") is False


@pytest.mark.usefixtures("admin_user")
@pytest.mark.parametrize(
    "target",
    [
        "https://evil.example",
        "//evil.example",
        "http://evil.example/admin"
    ]
)
def test_admin_login_rejects_external_next_redirect(
    client: FlaskClient,
    target: str
) -> None:
    """
    Comprueba que el inicio de sesión rechaza las
    redirecciones hacia sitios externos.
    """

    csrf_token = get_csrf_token(
        client,
        f"/admin/login?next={target}"
    )

    response = client.post(
        f"/admin/login?next={target}",
        data={
            "csrf_token": csrf_token,
            "username": "test_admin",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/")


# ============================================================
# ERRORES EN LAS OPERACIONES DE MENSAJES
# ============================================================

def test_toggle_message_read_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al cambiar el estado de lectura
    provoca una reversión de la transacción.
    """

    message_id = create_sample_message(
        database,
        is_read=False
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-read",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert message is not None
    assert message.is_read is False


def test_delete_message_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al eliminar un mensaje
    provoca una reversión de la transacción.
    """

    message_id = create_sample_message(database)

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert message is not None


# ============================================================
# CIERRE Y REAPERTURA DE CONSULTAS
# ============================================================

@pytest.mark.usefixtures("frozen_time")
def test_admin_can_close_message(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede cerrar una consulta
    y que se registra correctamente la fecha de cierre.
    """

    message_id = create_sample_message(
        database,
        closed_at=None,
        is_read=False
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert response.status_code == 302
    assert message is not None
    assert message.closed_at is not None

    # Cerrar una consulta no debe modificar su estado de lectura.
    assert message.is_read is False


def test_admin_can_reopen_message(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que un administrador puede reabrir una consulta
    y que la fecha de cierre vuelve a ser None.
    """

    message_id = create_sample_message(
        database,
        closed_at=datetime(2026, 10, 1, tzinfo=UTC),
        is_read=True
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert response.status_code == 302
    assert message is not None
    assert message.closed_at is None

    # Reabrir una consulta tampoco debe modificar su lectura.
    assert message.is_read is True


@pytest.mark.usefixtures("frozen_time")
def test_admin_can_close_message_again_after_reopening(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que una consulta reabierta puede cerrarse
    nuevamente y que se registra una nueva fecha de cierre.
    """

    message_id = create_sample_message(
        database,
        closed_at=datetime(2026, 10, 1, tzinfo=UTC)
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    # Primero se reabre.
    authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert message is not None

    assert message.closed_at is None

    # Después se vuelve a cerrar.
    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert message is not None

    assert response.status_code == 302
    assert message.closed_at is not None


# ============================================================
# PROTECCIÓN CSRF DEL CIERRE Y REAPERTURA
# ============================================================

@pytest.mark.parametrize(
    "csrf_token",
    [
        None,
        "token-invalido"
    ],
    ids=[
        "sin-token",
        "token-invalido"
    ]
)
def test_toggle_message_closed_rejects_invalid_csrf(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    csrf_token: str | None
) -> None:
    """
    Comprueba que cerrar o reabrir una consulta requiere
    un token CSRF válido.
    """

    message_id = create_sample_message(
        database,
        closed_at=None
    )

    data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data=data
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert response.status_code == 400
    assert message is not None
    assert message.closed_at is None

    # También se comprueba la protección al intentar reabrir.
    message.closed_at = datetime(
        2026, 10, 1,
        tzinfo=UTC
    )
    database.session.commit()

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data=data
    )

    database.session.expire_all()
    message = database.session.get(Message, message_id)

    assert response.status_code == 400
    assert message is not None
    assert message.closed_at is not None


# ============================================================
# CÁLCULO DE FECHAS LÍMITE
# ============================================================

@pytest.mark.parametrize(
    "initial_date, expected_date",
    [
        # Final de enero en un año no bisiesto.
        (
            (2025, 1, 31),
            (2025, 4, 30)
        ),

        # Final de noviembre hasta febrero de un año no bisiesto.
        (
            (2026, 11, 30),
            (2027, 2, 28)
        ),

        # Final de noviembre hasta febrero de un año bisiesto.
        (
            (2023, 11, 30),
            (2024, 2, 29)
        ),

        # Cambio de año.
        (
            (2026, 12, 15),
            (2027, 3, 15)
        )
    ]
)
def test_add_calendar_months_calculates_correct_deadline(
    initial_date: tuple[int, int, int],
    expected_date: tuple[int, int, int]
) -> None:
    """
    Comprueba que sumar tres meses naturales respeta
    los finales de mes y los años bisiestos.
    """

    year, month, day = initial_date

    initial = datetime(
        year,
        month,
        day,
        12, 30,
        tzinfo=UTC
    )

    result = add_calendar_months(initial, 3)

    assert (
        result.year,
        result.month,
        result.day
    ) == expected_date

    assert result.hour == 12
    assert result.minute == 30
    assert result.tzinfo == UTC


def test_message_without_closed_at_has_no_retention_deadline() -> None:
    """
    Comprueba que una consulta abierta no tiene fecha límite
    de conservación ni se considera caducada.
    """

    result = get_message_retention_info(None)

    assert result["status"] == "open"
    assert result["deadline"] is None


def test_message_retention_is_active_outside_warning_period() -> None:
    """
    Comprueba que una consulta permanece dentro del plazo
    cuando todavía faltan más de quince días para caducar.
    """

    closed_at = datetime(
        2026, 1, 1,
        tzinfo=UTC
    )

    deadline = add_calendar_months(closed_at, 3)

    now = datetime(
        2026, 3, 1,
        tzinfo=UTC
    )

    result = get_message_retention_info(
        closed_at,
        now
    )

    assert result["status"] == "active"
    assert result["deadline"] == deadline


def test_message_retention_is_expiring_within_fifteen_days() -> None:
    """
    Comprueba que una consulta se considera próxima a caducar
    cuando faltan quince días o menos.
    """

    closed_at = datetime(
        2026, 1, 1,
        tzinfo=UTC
    )

    deadline = add_calendar_months(closed_at, 3)

    now = deadline - timedelta(days=15)

    result = get_message_retention_info(
        closed_at,
        now
    )

    assert result["status"] == "expiring"
    assert result["deadline"] == deadline


def test_message_retention_is_active_with_sixteen_days_remaining() -> None:
    """
    Comprueba que una consulta todavía no se considera próxima
    a caducar cuando faltan exactamente dieciséis días.
    """

    closed_at = datetime(
        2026, 1, 1,
        tzinfo=UTC
    )

    deadline = add_calendar_months(closed_at, 3)

    now = deadline - timedelta(days=16)

    result = get_message_retention_info(
        closed_at,
        now
    )

    assert result["status"] == "active"


def test_message_retention_is_expired_at_deadline() -> None:
    """
    Comprueba que una consulta se considera caducada
    justo cuando alcanza su fecha límite.
    """

    closed_at = datetime(
        2026, 1, 1,
        tzinfo=UTC
    )

    deadline = add_calendar_months(closed_at, 3)

    result = get_message_retention_info(
        closed_at,
        deadline
    )

    assert result["status"] == "expired"
    assert result["deadline"] == deadline


def test_message_retention_is_expired_after_deadline() -> None:
    """
    Comprueba que una consulta sigue considerándose caducada
    después de superar su fecha límite.
    """

    closed_at = datetime(
        2026, 1, 1,
        tzinfo=UTC
    )

    deadline = add_calendar_months(closed_at, 3)

    now = deadline + timedelta(seconds=1)

    result = get_message_retention_info(
        closed_at,
        now
    )

    assert result["status"] == "expired"


# ============================================================
# VISUALIZACIÓN DEL ESTADO DE CONSERVACIÓN
# ============================================================

@pytest.mark.usefixtures("frozen_time")
def test_admin_messages_list_displays_retention_information(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el listado administrativo muestra
    las fechas de cierre y los estados de conservación
    correspondientes a cada consulta.
    """

    create_sample_message(
        database,
        subject="Consulta abierta",
        closed_at=None
    )

    create_sample_message(
        database,
        subject="Consulta cerrada",
        closed_at=datetime(
            2026, 10, 1,
            tzinfo=UTC
        )
    )

    response = authenticated_client.get("/admin/messages")

    html = response.get_data(as_text=True)

    assert response.status_code == 200

    # Obtener las filas correspondientes a cada consulta.
    open_row = get_message_row(html, "Consulta abierta")
    closed_row = get_message_row(html, "Consulta cerrada")

    assert open_row is not None
    assert closed_row is not None

    # Comprobar la consulta abierta.
    open_row_text = open_row.get_text(" ", strip=True)

    assert "Sin iniciar" in open_row_text
    assert "—" in open_row_text

    # Comprobar la consulta cerrada.
    closed_row_text = closed_row.get_text(" ", strip=True)

    assert "01/10/2026" in closed_row_text
    assert "Dentro del plazo" in closed_row_text


@pytest.mark.usefixtures("frozen_time")
def test_admin_message_detail_displays_retention_information(
    authenticated_client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que el detalle de una consulta muestra
    su fecha de cierre y su estado de conservación.
    """

    message_id = create_sample_message(
        database,
        closed_at=datetime(
            2026, 10, 1,
            tzinfo=UTC
        )
    )

    response = authenticated_client.get(
        f"/admin/messages/{message_id}"
    )

    html = response.get_data(as_text=True)

    assert response.status_code == 200

    # Comprobar el valor de la fecha de cierre.
    assert "01/10/2026 a las 00:00" in html

    # Comprobar el estado de conservación.
    assert "Dentro del plazo" in html

    # Comprobar la fecha límite de conservación.
    assert re.search(r"Fecha límite:\s+01/01/2027", html)


# ============================================================
# ELIMINACIÓN MASIVA DE MENSAJES CADUCADOS
# ============================================================

def test_admin_can_delete_expired_messages(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    frozen_time: datetime
) -> None:
    """
    Comprueba que la eliminación masiva elimina las consultas
    cerradas cuyo plazo de conservación ya ha caducado.
    """

    now = frozen_time

    expired_closed_at = add_calendar_months(now, -4)

    expired_id = create_sample_message(
        database,
        subject="Consulta caducada",
        closed_at=expired_closed_at
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()

    expired_message = database.session.get(
        Message,
        expired_id
    )

    assert response.status_code == 302
    assert expired_message is None
    assert Message.query.count() == 0


def test_bulk_deletion_preserves_open_messages(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    frozen_time: datetime
) -> None:
    """
    Comprueba que la eliminación masiva nunca elimina
    consultas que continúan abiertas.
    """

    now = frozen_time

    create_sample_message(
        database,
        subject="Consulta abierta",
        closed_at=None
    )

    create_sample_message(
        database,
        subject="Consulta caducada",
        closed_at=add_calendar_months(now, -4)
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()

    remaining_messages = Message.query.all()

    assert response.status_code == 302
    assert len(remaining_messages) == 1
    assert remaining_messages[0].subject == "Consulta abierta"
    assert remaining_messages[0].closed_at is None


def test_bulk_deletion_preserves_messages_within_retention_period(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    frozen_time: datetime
) -> None:
    """
    Comprueba que la eliminación masiva conserva las consultas
    cerradas cuyo plazo de tres meses todavía no ha terminado.
    """

    now = frozen_time

    create_sample_message(
        database,
        subject="Consulta dentro del plazo",
        closed_at=add_calendar_months(now, -2)
    )

    create_sample_message(
        database,
        subject="Consulta caducada",
        closed_at=add_calendar_months(now, -4)
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()

    remaining_messages = Message.query.all()

    assert response.status_code == 302
    assert len(remaining_messages) == 1
    assert (
        remaining_messages[0].subject
        == "Consulta dentro del plazo"
    )


def test_bulk_deletion_preserves_all_messages_when_none_are_expired(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    frozen_time: datetime
) -> None:
    """
    Comprueba que la eliminación masiva no elimina nada
    cuando no existen consultas caducadas.
    """

    now = frozen_time

    create_sample_message(
        database,
        subject="Consulta abierta",
        closed_at=None
    )

    create_sample_message(
        database,
        subject="Consulta dentro del plazo",
        closed_at=add_calendar_months(now, -2)
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    database.session.expire_all()

    assert response.status_code == 302
    assert Message.query.count() == 2


# ============================================================
# PROTECCIÓN CSRF DE LA ELIMINACIÓN MASIVA
# ============================================================

@pytest.mark.parametrize(
    "csrf_token",
    [
        None,
        "token-invalido"
    ],
    ids=[
        "sin-token",
        "token-invalido"
    ]
)
def test_bulk_deletion_rejects_invalid_csrf(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    csrf_token: str | None,
    frozen_time: datetime
):
    """
    Comprueba que la eliminación masiva requiere
    un token CSRF válido.
    """

    now = frozen_time

    message_id = create_sample_message(
        database,
        closed_at=add_calendar_months(now, -4)
    )

    data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data=data
    )

    database.session.expire_all()

    message = database.session.get(Message, message_id)

    assert response.status_code == 400
    assert message is not None
    assert Message.query.count() == 1


# ============================================================
# AUTENTICACIÓN DE LAS NUEVAS OPERACIONES
# ============================================================

def test_toggle_message_closed_requires_authentication(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que cerrar o reabrir una consulta requiere
    una sesión administrativa.
    """

    message_id = create_sample_message(database)

    csrf_token = get_csrf_token(
        client,
        "/admin/login"
    )

    response = client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_bulk_deletion_requires_authentication(client: FlaskClient) -> None:
    """
    Comprueba que la eliminación masiva requiere
    una sesión administrativa.
    """

    csrf_token = get_csrf_token(
        client,
        "/admin/login"
    )

    response = client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


# ============================================================
# ERRORES DE BASE DE DATOS EN EL CIERRE Y REAPERTURA
# ============================================================

@pytest.mark.usefixtures("frozen_time")
def test_toggle_message_closed_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al cerrar una consulta provoca
    una reversión de la transacción.
    """

    message_id = create_sample_message(
        database,
        closed_at=None
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()

    message = database.session.get(
        Message,
        message_id
    )

    assert message is not None
    assert message.closed_at is None


def test_toggle_message_reopen_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al reabrir una consulta provoca
    una reversión y conserva la fecha de cierre original.
    """

    original_closed_at = datetime(
        2026, 10, 1,
        tzinfo=UTC
    )

    message_id = create_sample_message(
        database,
        closed_at=original_closed_at
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        f"/admin/messages/{message_id}"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/messages/{message_id}/toggle-closed",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()

    message = database.session.get(
        Message,
        message_id
    )

    assert message is not None
    assert message.closed_at is not None

    # SQLite puede devolver los DateTime sin información de zona horaria.
    stored_closed_at = message.closed_at

    if stored_closed_at.tzinfo is None:
        stored_closed_at = stored_closed_at.replace(
            tzinfo=UTC
        )

    assert stored_closed_at == original_closed_at


# ============================================================
# ERRORES DE BASE DE DATOS EN LA ELIMINACIÓN MASIVA
# ============================================================

def test_bulk_deletion_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch,
    frozen_time: datetime
) -> None:
    """
    Comprueba que un error al eliminar masivamente los mensajes
    provoca una reversión y conserva todos los registros.
    """

    now = frozen_time

    expired_id = create_sample_message(
        database,
        subject="Consulta caducada",
        closed_at=add_calendar_months(now, -4)
    )

    open_id = create_sample_message(
        database,
        subject="Consulta abierta",
        closed_at=None
    )

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/messages"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        "/admin/messages/delete-expired",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()

    expired_message = database.session.get(
        Message,
        expired_id
    )

    open_message = database.session.get(
        Message,
        open_id
    )

    assert expired_message is not None
    assert open_message is not None
    assert Message.query.count() == 2
