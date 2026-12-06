
"""
Pruebas del formulario público de contacto y del servicio de correo.
"""

import re

import pytest

from app.models import Message
from app.services import email as email_service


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


def valid_contact_data(csrf_token):
    """
    Devuelve un conjunto de datos válidos para el formulario.
    """

    return {
        "csrf_token": csrf_token,
        "name": "Usuario de prueba",
        "email": "usuario@example.com",
        "subject": "Mensaje de prueba",
        "message": "Este es un mensaje de prueba.",
        "submit": "Enviar mensaje"
    }


def force_commit_failure(monkeypatch, database):
    """
    Simula un error al confirmar una transacción
    en la base de datos.
    """

    session = database.session()

    def fail_commit():
        raise RuntimeError("Error simulado al guardar.")

    monkeypatch.setattr(session, "commit", fail_commit)


# ============================================================
# REPRESENTACIÓN DE MENSAJES
# ============================================================

def test_message_repr():
    message = Message(id=1, subject="Consulta")
    assert repr(message) == "<Message 1: Consulta>"


# ============================================================
# VISUALIZACIÓN DEL FORMULARIO
# ============================================================

def test_contact_page_returns_200(client):
    """
    Comprueba que la página de contacto se muestra correctamente.
    """

    response = client.get("/contact")

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_contact_page_does_not_consume_rate_limit(client):
    """
    Comprueba que consultar el formulario no consume
    el límite de envíos por hora.
    """

    for _ in range(7):
        response = client.get("/contact")
        assert response.status_code == 200


# ============================================================
# REPRESENTACIÓN DE MENSAJES
# ============================================================

# ============================================================
# VALIDACIÓN DEL FORMULARIO
# ============================================================

def test_contact_rejects_empty_fields(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que no se acepta un formulario con campos vacíos.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    csrf_token = get_csrf_token(client, "/contact")

    response = client.post(
        "/contact",
        data={
            "csrf_token": csrf_token,
            "name": "",
            "email": "",
            "subject": "",
            "message": ""
        }
    )

    assert response.status_code == 200
    assert Message.query.count() == 0


def test_contact_rejects_invalid_email(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que se rechazan direcciones de correo incorrectas.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    csrf_token = get_csrf_token(client, "/contact")

    data = valid_contact_data(csrf_token)
    data["email"] = "correo-no-valido"

    response = client.post(
        "/contact",
        data=data
    )

    assert response.status_code == 200
    assert Message.query.count() == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "A" * 101),
        ("email", "a" * 245 + "@example.com"),
        ("subject", "A" * 181),
        ("message", "A" * 10001)
    ]
)
def test_contact_rejects_fields_exceeding_maximum_length(
    client,
    database,
    monkeypatch,
    field,
    value
):
    """
    Comprueba que los campos respetan sus límites de longitud.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    csrf_token = get_csrf_token(client, "/contact")

    data = valid_contact_data(csrf_token)
    data[field] = value

    response = client.post(
        "/contact",
        data=data
    )

    assert response.status_code == 200
    assert Message.query.count() == 0


# ============================================================
# PROTECCIÓN CSRF
# ============================================================

def test_contact_rejects_post_without_csrf_token(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que se rechazan los envíos sin token CSRF.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    response = client.post(
        "/contact",
        data={
            "name": "Usuario de prueba",
            "email": "usuario@example.com",
            "subject": "Mensaje de prueba",
            "message": "Contenido del mensaje."
        }
    )

    assert response.status_code == 400
    assert Message.query.count() == 0


def test_contact_rejects_invalid_csrf_token(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que se rechazan los tokens CSRF incorrectos.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    response = client.post(
        "/contact",
        data={
            "csrf_token": "token-invalido",
            "name": "Usuario de prueba",
            "email": "usuario@example.com",
            "subject": "Mensaje de prueba",
            "message": "Contenido del mensaje."
        }
    )

    assert response.status_code == 400
    assert Message.query.count() == 0


# ============================================================
# ALMACENAMIENTO DE MENSAJES
# ============================================================

def test_contact_saves_message_in_database(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que un mensaje válido se guarda en SQLite.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    csrf_token = get_csrf_token(client, "/contact")

    response = client.post(
        "/contact",
        data=valid_contact_data(csrf_token)
    )

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.name == "Usuario de prueba"
    assert saved_message.subject == "Mensaje de prueba"
    assert saved_message.message == "Este es un mensaje de prueba."


def test_contact_strips_whitespace_from_fields(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que se eliminan los espacios sobrantes
    al principio y al final de los campos.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    csrf_token = get_csrf_token(client, "/contact")

    data = valid_contact_data(csrf_token)

    data.update({
        "name": " Usuario de prueba ",
        "email": " usuario@example.com ",
        "subject": " Asunto de prueba ",
        "message": " Mensaje de prueba "
    })

    response = client.post(
        "/contact",
        data=data
    )

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.name == "Usuario de prueba"
    assert saved_message.email == "usuario@example.com"
    assert saved_message.subject == "Asunto de prueba"
    assert saved_message.message == "Mensaje de prueba"


# ============================================================
# INTEGRACIÓN CON RESEND
# ============================================================

def test_contact_marks_email_as_sent(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que el estado del correo pasa a sent
    cuando el servicio de notificación tiene éxito.
    """

    def fake_send(message):
        return True

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        fake_send
    )

    csrf_token = get_csrf_token(client, "/contact")

    response = client.post(
        "/contact",
        data=valid_contact_data(csrf_token)
    )

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.email_status == "sent"


def test_contact_marks_email_as_failed(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que el mensaje se conserva en SQLite
    cuando falla el envío de la notificación.
    """

    def fake_send(message):
        return False

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        fake_send
    )

    csrf_token = get_csrf_token(client, "/contact")

    response = client.post(
        "/contact",
        data=valid_contact_data(csrf_token)
    )

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.email_status == "failed"
    assert Message.query.count() == 1


def test_contact_does_not_lose_message_when_email_fails(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que un fallo de Resend no provoca
    la pérdida del mensaje de contacto.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: False
    )

    csrf_token = get_csrf_token(client, "/contact")

    response = client.post(
        "/contact",
        data=valid_contact_data(csrf_token)
    )

    assert response.status_code == 302
    assert Message.query.count() == 1


# ============================================================
# PROTECCIÓN CONTRA XSS
# ============================================================

def test_contact_escapes_xss_when_displaying_message(
    client,
    authenticated_client,
    database,
    monkeypatch
):
    """
    Comprueba que un contenido potencialmente malicioso
    se conserva en SQLite, pero se escapa al mostrarlo
    en el panel de administración.
    """

    malicious_script = "<script>alert(1)</script>"

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: False
    )

    csrf_token = get_csrf_token(client, "/contact")

    data = valid_contact_data(csrf_token)
    data["name"] = malicious_script
    data["message"] = malicious_script

    response = client.post(
        "/contact",
        data=data
    )

    assert response.status_code == 302

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert saved_message is not None
    assert saved_message.name == malicious_script
    assert saved_message.message == malicious_script

    detail_response = authenticated_client.get(
        f"/admin/messages/{saved_message.id}"
    )

    html = detail_response.get_data(as_text=True)

    assert detail_response.status_code == 200
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert malicious_script not in html


# ============================================================
# LIMITACIÓN DE PETICIONES
# ============================================================

def test_contact_rate_limit_allows_five_submissions(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que se permiten cinco envíos válidos
    desde una misma dirección IP.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: False
    )

    csrf_token = get_csrf_token(client, "/contact")

    for _ in range(5):
        response = client.post(
            "/contact",
            data=valid_contact_data(csrf_token)
        )

        assert response.status_code == 302

    assert Message.query.count() == 5


def test_contact_rate_limit_blocks_sixth_submission(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que el sexto envío dentro de la hora
    es rechazado con un error HTTP 429.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: False
    )

    csrf_token = get_csrf_token(client, "/contact")

    for _ in range(5):
        response = client.post(
            "/contact",
            data=valid_contact_data(csrf_token)
        )

        assert response.status_code == 302

    blocked_response = client.post(
        "/contact",
        data=valid_contact_data(csrf_token)
    )

    assert blocked_response.status_code == 429
    assert Message.query.count() == 5


# ============================================================
# SERVICIO DE CORREO
# ============================================================

def test_email_service_returns_false_without_configuration(
    app
):
    """
    Comprueba que el servicio de correo devuelve False
    cuando no existe una configuración válida de Resend.
    """

    with app.app_context():
        app.config["RESEND_API_KEY"] = None
        app.config["RESEND_SENDER"] = None
        app.config["CONTACT_EMAIL"] = None

        from types import SimpleNamespace

        message = SimpleNamespace(
            name="Usuario",
            email="usuario@example.com",
            subject="Prueba",
            message="Mensaje de prueba"
        )

        result = email_service.send_contact_notification(
            message
        )

        assert result is False


def test_email_service_escapes_html_content(
    app,
    monkeypatch
):
    """
    Comprueba que el contenido HTML se escapa
    antes de enviarse mediante Resend.
    """

    from types import SimpleNamespace

    captured_params = {}

    def fake_resend_send(params):
        captured_params.update(params)
        return {"id": "test-email-id"}

    with app.app_context():
        app.config["RESEND_API_KEY"] = "test-api-key"
        app.config["RESEND_SENDER"] = "test@example.com"
        app.config["CONTACT_EMAIL"] = "recipient@example.com"

        monkeypatch.setattr(
            email_service.resend.Emails,
            "send",
            fake_resend_send
        )

        malicious_script = "<script>alert(1)</script>"

        message = SimpleNamespace(
            name=malicious_script,
            email="usuario@example.com",
            subject=malicious_script,
            message=malicious_script
        )

        result = email_service.send_contact_notification(
            message
        )

    assert result is True
    assert captured_params["to"] == ["recipient@example.com"]

    html = captured_params["html"]

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert malicious_script not in html


def test_email_service_handles_resend_exception(
    app,
    monkeypatch
):
    """
    Comprueba que el servicio devuelve False cuando
    Resend produce una excepción durante el envío.
    """

    from types import SimpleNamespace

    def fail_resend_send(params):
        raise RuntimeError("Error simulado de Resend.")

    with app.app_context():
        app.config["RESEND_API_KEY"] = "test-api-key"
        app.config["RESEND_SENDER"] = "test@example.com"
        app.config["CONTACT_EMAIL"] = "recipient@example.com"

        monkeypatch.setattr(
            email_service.resend.Emails,
            "send",
            fail_resend_send
        )

        message = SimpleNamespace(
            name="Usuario de prueba",
            email="usuario@example.com",
            subject="Prueba de error",
            message="Mensaje de prueba."
        )

        result = email_service.send_contact_notification(
            message
        )

    assert result is False


# ============================================================
# ERRORES EN LAS OPERACIONES DEL FORMULARIO
# ============================================================

def test_contact_handles_database_save_error(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que un error al guardar un mensaje
    de contacto provoca una reversión de la transacción.
    """

    csrf_token = get_csrf_token(client, "/contact")

    force_commit_failure(monkeypatch, database)

    response = client.post(
        "/contact",
        data={
            "csrf_token": csrf_token,
            "name": "Usuario de prueba",
            "email": "usuario@example.com",
            "subject": "Consulta de prueba",
            "message": "Este es un mensaje de prueba.",
            "submit": "Enviar"
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/contact")
    assert Message.query.count() == 0


def test_contact_handles_email_status_update_error(
    client,
    database,
    monkeypatch
):
    """
    Comprueba que, si falla la actualización del estado
    del correo, el mensaje original permanece guardado.
    """

    csrf_token = get_csrf_token(client, "/contact")

    session = database.session()
    original_commit = session.commit
    commit_calls = 0

    def fail_second_commit():
        nonlocal commit_calls

        commit_calls += 1

        if commit_calls == 2:
            raise RuntimeError(
                "Error simulado al actualizar el correo."
            )

        return original_commit()

    monkeypatch.setattr(
        session,
        "commit",
        fail_second_commit
    )

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: True
    )

    response = client.post(
        "/contact",
        data={
            "csrf_token": csrf_token,
            "name": "Usuario de prueba",
            "email": "usuario@example.com",
            "subject": "Consulta de prueba",
            "message": "Este es un mensaje de prueba.",
            "submit": "Enviar"
        }
    )

    assert response.status_code == 302
    assert commit_calls == 2

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert saved_message is not None
    assert saved_message.name == "Usuario de prueba"
    assert saved_message.subject == "Consulta de prueba"
    assert saved_message.message == "Este es un mensaje de prueba."
    assert saved_message.email_status == "pending"
