
"""
Pruebas de autenticación y gestión del panel de administración.
"""

import re

import pytest

from app.models import Message, User


def get_csrf_token(client, url):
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


def create_sample_message(database, **overrides):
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


# ============================================================
# MODELO DE USUARIO Y CONTRASEÑAS
# ============================================================

def test_user_password_is_stored_as_hash(admin_user, database):
    """
    Comprueba que la contraseña no se almacena en texto plano.
    """

    user = database.session.get(User, admin_user)

    assert user is not None
    assert user.password_hash != "TestPassword123!"
    assert user.check_password("TestPassword123!")


def test_user_rejects_incorrect_password(admin_user, database):
    """
    Comprueba que el modelo rechaza una contraseña incorrecta.
    """

    user = database.session.get(User, admin_user)

    assert user is not None
    assert not user.check_password("WrongPassword123!")


def test_inactive_user_is_not_active(database):
    """
    Comprueba que una cuenta desactivada no se considera activa.
    """

    user = User(
        username="inactive_user",
        active=False
    )
    user.set_password("TestPassword123!")

    database.session.add(user)
    database.session.commit()

    assert user.is_active is False


# ============================================================
# INICIO DE SESIÓN
# ============================================================

def test_admin_login_page_returns_200(client):
    """
    Comprueba que se puede acceder a la página de inicio de sesión.
    """

    response = client.get("/admin/login")

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_admin_login_with_valid_credentials(
    client,
    admin_user,
    database
):
    """
    Comprueba que un administrador puede iniciar sesión
    con sus credenciales correctas.
    """

    user = database.session.get(User, admin_user)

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


def test_admin_login_rejects_invalid_credentials(
    client,
    admin_user,
    database
):
    """
    Comprueba que no se permite iniciar sesión con
    un nombre de usuario o contraseña incorrectos.
    """

    user = database.session.get(User, admin_user)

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

    invalid_password_response = client.post(
        "/admin/login",
        data={
            "csrf_token": csrf_token,
            "username": user.username,
            "password": "WrongPassword123!"
        }
    )

    assert invalid_password_response.status_code == 200

    dashboard_response = client.get("/admin/")

    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_login_rejects_inactive_user(
    client,
    database
):
    """
    Comprueba que una cuenta desactivada no puede iniciar sesión.
    """

    user = User(
        username="inactive_user",
        active=False
    )
    user.set_password("TestPassword123!")

    database.session.add(user)
    database.session.commit()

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

    dashboard_response = client.get("/admin/")

    assert dashboard_response.status_code == 302
    assert "/admin/login" in dashboard_response.headers["Location"]


def test_admin_login_rejects_missing_csrf_token(
    client,
    admin_user,
    database
):
    """
    Comprueba que el formulario de inicio de sesión
    rechaza las peticiones sin token CSRF.
    """

    user = database.session.get(User, admin_user)

    response = client.post(
        "/admin/login",
        data={
            "username": user.username,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 400


# ============================================================
# CIERRE DE SESIÓN
# ============================================================

def test_admin_logout(
    authenticated_client
):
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


def test_admin_logout_rejects_get_request(
    authenticated_client
):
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
    client,
    route
):
    """
    Comprueba que las principales rutas administrativas
    requieren una sesión autenticada.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_dashboard(
    authenticated_client
):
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
    authenticated_client,
    database
):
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


def test_dashboard_without_messages(
    authenticated_client,
    database
):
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
    authenticated_client,
    database
):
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
    authenticated_client,
    database
):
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
    authenticated_client,
    database
):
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
    authenticated_client,
    database
):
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
    authenticated_client,
    database
):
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
    authenticated_client,
    route
):
    """
    Comprueba que se obtiene un error 404 al intentar
    consultar o modificar un mensaje inexistente.
    """

    if route.endswith("/toggle-read") or route.endswith("/delete"):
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

def test_create_admin_command_creates_user(
    runner,
    database
):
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


def test_create_admin_command_prevents_duplicate_users(
    runner,
    admin_user,
    database
):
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


def test_create_admin_command_rejects_short_password(
    runner,
    database
):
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
