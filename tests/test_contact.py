"""
Pruebas del formulario público de contacto y del servicio de correo.
"""

import re

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_sqlalchemy import SQLAlchemy

from app.models import Message
from app.services import email as email_service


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


def valid_contact_data(csrf_token: str) -> dict[str, str | bool]:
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


def force_commit_failure(monkeypatch: pytest.MonkeyPatch, database: SQLAlchemy) -> None:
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

def test_message_repr() -> None:
    """Comprueba la representación textual de Message."""

    message = Message(id=1, subject="Consulta") # pyright: ignore[reportCallIssue]

    assert repr(message) == "<Message 1: Consulta>"


# ============================================================
# VISUALIZACIÓN DEL FORMULARIO
# ============================================================

def test_contact_page_returns_200(client: FlaskClient) -> None:
    """
    Comprueba que la página de contacto se muestra correctamente.
    """

    response = client.get("/contact")

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_contact_page_does_not_consume_rate_limit(client: FlaskClient) -> None:
    """
    Comprueba que consultar el formulario no consume
    el límite de envíos por hora.
    """

    for _ in range(7):
        response = client.get("/contact")
        assert response.status_code == 200


def test_contact_privacy_checkbox_is_unchecked_by_default(client: FlaskClient) -> None:
    """
    Comprueba que la casilla de información de privacidad
    aparece inicialmente desmarcada.
    """

    response = client.get("/contact")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    checkbox_match = re.search(
        r'<input\b(?=[^>]*\bid="privacy_notice_acknowledged")'
        r'(?=[^>]*\btype="checkbox")[^>]*>',
        html
    )

    assert checkbox_match is not None

    checkbox_html = checkbox_match.group(0)

    assert re.search(
        r'\bchecked(?:\s|=|>)',
        checkbox_html
    ) is None


# ============================================================
# VALIDACIÓN DEL FORMULARIO
# ============================================================

@pytest.mark.usefixtures("database")
def test_contact_rejects_empty_fields(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_rejects_invalid_email(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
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
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: str
) -> None:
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

@pytest.mark.usefixtures("database")
def test_contact_rejects_post_without_csrf_token(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_rejects_invalid_csrf_token(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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

@pytest.mark.usefixtures("database")
def test_contact_saves_message_in_database(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_strips_whitespace_from_fields(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_saves_privacy_acknowledgement_as_false(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que se guarda False cuando el visitante
    envía el formulario sin marcar la casilla de privacidad.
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

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.privacy_notice_acknowledged is False


@pytest.mark.usefixtures("database")
def test_contact_saves_privacy_acknowledgement_as_true(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que se guarda True cuando el visitante
    marca la casilla de privacidad.
    """

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        lambda message: False
    )

    csrf_token = get_csrf_token(client, "/contact")

    data = valid_contact_data(csrf_token)
    data["privacy_notice_acknowledged"] = "y"

    response = client.post(
        "/contact",
        data=data
    )

    saved_message = Message.query.filter_by(
        email="usuario@example.com"
    ).first()

    assert response.status_code == 302
    assert saved_message is not None
    assert saved_message.privacy_notice_acknowledged is True


# ============================================================
# INTEGRACIÓN CON RESEND
# ============================================================

@pytest.mark.usefixtures("database")
def test_contact_marks_email_as_sent(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el estado del correo pasa a sent
    cuando el servicio de notificación tiene éxito.
    """

    def fake_send(_message):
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


@pytest.mark.usefixtures("database")
def test_contact_marks_email_as_failed(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el mensaje se conserva en SQLite
    cuando falla el envío de la notificación.
    """

    def fake_send(_message):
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


@pytest.mark.usefixtures("database")
def test_contact_does_not_lose_message_when_email_fails(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_preserves_message_when_email_service_raises(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el mensaje se conserva en SQLite
    cuando ocurre un error inesperado
    en el envío de la notificación.
    """

    def fail_send(_message):
        raise RuntimeError("Error inesperado")

    monkeypatch.setattr(
        "app.routes.main.send_contact_notification",
        fail_send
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


# ============================================================
# PROTECCIÓN CONTRA XSS
# ============================================================

@pytest.mark.usefixtures("database")
def test_contact_escapes_xss_when_displaying_message(
    client: FlaskClient,
    authenticated_client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        # Correo electrónico.
        ("email", "usuario@example.com\nBcc: atacante@example.com"),
        ("email", "usuario@example.com\r\nBcc: atacante@example.com"),
        ("email", "usuario\t@example.com"),

        # Nombre.
        ("name", "Usuario\nBcc: atacante@example.com"),
        ("name", "Usuario\r\nBcc: atacante@example.com"),
        ("name", "Usuario\tde prueba"),

        # Asunto.
        ("subject", "Consulta\nBcc: atacante@example.com"),
        ("subject", "Consulta\r\nBcc: atacante@example.com"),
        ("subject", "Consulta\tcon tabulación")
    ]
)
def test_contact_rejects_control_characters(
    client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que se rechazan caracteres de control
    en nombre, correo electrónico y asunto.
    """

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
# LIMITACIÓN DE PETICIONES
# ============================================================

@pytest.mark.usefixtures("database")
def test_contact_rate_limit_allows_five_submissions(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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


@pytest.mark.usefixtures("database")
def test_contact_rate_limit_blocks_sixth_submission(
    client: FlaskClient,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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

def test_email_service_returns_false_without_configuration(app: Flask) -> None:
    """
    Comprueba que el servicio de correo devuelve False
    cuando no existe una configuración válida de Resend.
    """

    with app.app_context():
        app.config["RESEND_API_KEY"] = None
        app.config["RESEND_SENDER"] = None
        app.config["CONTACT_EMAIL"] = None

        message = Message(
            name="Usuario de prueba", # pyright: ignore[reportCallIssue]
            email="usuario@example.com", # pyright: ignore[reportCallIssue]
            subject="Prueba de error", # pyright: ignore[reportCallIssue]
            message="Mensaje de prueba." # pyright: ignore[reportCallIssue]
        )

        result = email_service.send_contact_notification(
            message
        )

        assert result is False


def test_email_service_escapes_html_content(
    app: Flask,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el contenido HTML se escapa
    antes de enviarse mediante Resend.
    """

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

        message = Message(
            name=malicious_script, # pyright: ignore[reportCallIssue]
            email="usuario@example.com", # pyright: ignore[reportCallIssue]
            subject=malicious_script, # pyright: ignore[reportCallIssue]
            message=malicious_script # pyright: ignore[reportCallIssue]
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
    app: Flask,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que el servicio devuelve False cuando
    Resend produce una excepción durante el envío.
    """

    def fail_resend_send(_params):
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

        message = Message(
            name="Usuario de prueba", # pyright: ignore[reportCallIssue]
            email="usuario@example.com", # pyright: ignore[reportCallIssue]
            subject="Prueba de error", # pyright: ignore[reportCallIssue]
            message="Mensaje de prueba." # pyright: ignore[reportCallIssue]
        )

        result = email_service.send_contact_notification(
            message
        )

    assert result is False


# ============================================================
# ERRORES EN LAS OPERACIONES DEL FORMULARIO
# ============================================================

def test_contact_handles_database_save_error(
    client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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
    client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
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
