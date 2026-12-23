"""
Pruebas de las rutas públicas principales.
"""

import pytest
from flask import Flask, abort
from flask.testing import FlaskClient

from app import create_app
from app.extensions import db, get_client_ip, login_manager
from app.models import CodeStat, User
from config import TestingConfig


@pytest.mark.parametrize(
    "route",
    [
        "/",
        "/portfolio",
        "/badges",
        "/about",
        "/contact",
        "/privacy"
    ]
)
def test_public_pages_return_200(client: FlaskClient, route: str) -> None:
    """
    Comprueba que todas las páginas públicas
    responden correctamente mediante GET.
    """

    response = client.get(route)

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_portfolio_page_without_projects(client: FlaskClient) -> None:
    """
    Comprueba que el portfolio se muestra correctamente
    cuando todavía no existen proyectos publicados.
    """

    response = client.get("/portfolio")

    assert response.status_code == 200


def test_badges_page_without_badges(client: FlaskClient) -> None:
    """
    Comprueba que la página de insignias se muestra
    correctamente cuando no existen insignias publicadas.
    """

    response = client.get("/badges")

    assert response.status_code == 200


def test_privacy_page_displays_policy(client: FlaskClient) -> None:
    """
    Comprueba que la página de privacidad muestra
    correctamente los apartados principales de la política.
    """

    response = client.get("/privacy")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    # Estructura del documento.
    assert 'class="privacy-content"' in html
    assert 'class="privacy-document-header"' in html

    # Apartados principales.
    assert "<h2>1. Responsable del tratamiento</h2>" in html
    assert "<h2>2. Finalidad del tratamiento</h2>" in html
    assert "<h2>6. Plazo de conservación</h2>" in html
    assert "<h2>9. Derechos de las personas interesadas</h2>" in html
    assert "<h2>13. Cookies y tecnologías similares</h2>" in html

    # Contenido de la política.
    assert "tres meses naturales desde el cierre" in html
    assert "PythonAnywhere" in html
    assert "Resend" in html
    assert "Proton Mail" in html

    # Enlace a la AEPD.
    assert 'href="https://www.aepd.es/"' in html


# ============================================================
# MODELO DE ESTADÍSTICAS DE CÓDIGO
# ============================================================

def test_code_stat_repr() -> None:
    """Comprueba la representación textual de CodeStat."""

    code_stat = CodeStat(name="Python") # pyright: ignore[reportCallIssue]

    assert repr(code_stat) == "<CodeStat Python>"


# ============================================================
# CARGADOR DE USUARIOS DE FLASK-LOGIN
# ============================================================

def test_user_loader_returns_none_for_invalid_id(app: Flask) -> None:
    """
    Comprueba que el cargador devuelve None cuando
    el identificador del usuario no es válido.
    """

    with app.app_context():
        user_loader = login_manager.user_callback

        assert user_loader is not None
        assert user_loader("invalid") is None
        assert user_loader(None) is None


def test_user_loader_returns_none_for_inactive_user(app: Flask) -> None:
    """
    Comprueba que el cargador devuelve None cuando
    el usuario existe, pero está inactivo.
    """

    with app.app_context():
        user = User(
            username="inactive_user", # pyright: ignore[reportCallIssue]
            active=False # pyright: ignore[reportCallIssue]
        )
        user.set_password("TestPassword123!")

        db.session.add(user)
        db.session.commit()

        user_loader = login_manager.user_callback

        assert user_loader is not None
        assert user_loader(str(user.id)) is None


# ============================================================
# VALIDACIÓN DE SEGURIDAD
# ============================================================

def test_app_does_not_start_without_secret_key() -> None:
    """
    Comprueba que la aplicación no se inicia cuando
    no se ha configurado SECRET_KEY.
    """

    class MissingSecretKeyConfig(TestingConfig):
        SECRET_KEY = None

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(MissingSecretKeyConfig)


# ============================================================
# DETECCIÓN DE LA IP DEL CLIENTE
# ============================================================

def test_get_client_ip_uses_remote_addr_when_proxy_is_untrusted(app: Flask) -> None:
    """
    Comprueba que se utiliza REMOTE_ADDR cuando no se confía
    en el proxy, aunque exista una cabecera X-Real-IP.
    """

    app.config["TRUST_X_REAL_IP"] = False

    with app.test_request_context(
        "/",
        environ_base={"REMOTE_ADDR": "192.0.2.10"},
        headers={"X-Real-IP": "198.51.100.20"}
    ):
        assert get_client_ip() == "192.0.2.10"


def test_get_client_ip_uses_x_real_ip_when_proxy_is_trusted(app: Flask) -> None:
    """
    Comprueba que se utiliza X-Real-IP cuando se confía
    expresamente en el proxy y la dirección es válida.
    """

    app.config["TRUST_X_REAL_IP"] = True

    with app.test_request_context(
        "/",
        environ_base={"REMOTE_ADDR": "192.0.2.10"},
        headers={"X-Real-IP": "198.51.100.20"}
    ):
        assert get_client_ip() == "198.51.100.20"


@pytest.mark.parametrize(
    "forwarded_ip",
    [
        "",
        "not-an-ip"
    ]
)
def test_get_client_ip_falls_back_to_remote_addr_with_invalid_header(
    app: Flask,
    forwarded_ip: str
) -> None:
    """
    Comprueba que se utiliza REMOTE_ADDR cuando se confía
    en el proxy, pero X-Real-IP está vacía o es inválida.
    """

    app.config["TRUST_X_REAL_IP"] = True

    with app.test_request_context(
        "/",
        environ_base={"REMOTE_ADDR": "192.0.2.10"},
        headers={"X-Real-IP": forwarded_ip}
    ):
        assert get_client_ip() == "192.0.2.10"


# ============================================================
# PÁGINAS DE ERRORES
# ============================================================

def test_custom_403_page_is_displayed(client: FlaskClient, app: Flask) -> None:
    """Comprueba que se muestra la página personalizada 403."""

    app.add_url_rule(
        "/test-error-403",
        view_func=lambda: abort(403)
    )

    response = client.get("/test-error-403")

    assert response.status_code == 403

    html = response.get_data(as_text=True)

    assert "ERROR 403" in html
    assert "No tienes permiso para acceder." in html
    assert "Volver al inicio" in html
    assert "Ver mi portfolio" in html


def test_custom_404_page_is_displayed(client: FlaskClient) -> None:
    """Comprueba que se muestra la página personalizada 404."""

    response = client.get("/pagina-inexistente")

    assert response.status_code == 404

    html = response.get_data(as_text=True)

    assert "ERROR 404" in html
    assert "¡Vaya! Esta página no existe." in html
    assert "Volver al inicio" in html
    assert "Ver mi portfolio" in html


def test_custom_404_page_inherits_public_layout(client: FlaskClient) -> None:
    """Comprueba que la página 404 utiliza la plantilla pública."""

    response = client.get("/pagina-inexistente")

    html = response.get_data(as_text=True)

    assert response.status_code == 404

    # Elementos heredados de base.html.
    assert "site-header" in html
    assert "site-footer" in html


def test_custom_429_page_is_displayed(client: FlaskClient, app: Flask) -> None:
    """Comprueba que se muestra la página personalizada 429."""

    app.add_url_rule(
        "/test-error-429",
        view_func=lambda: abort(429)
    )

    response = client.get("/test-error-429")

    assert response.status_code == 429

    html = response.get_data(as_text=True)

    assert "ERROR 429" in html
    assert "¡Vaya! Vas demasiado rápido." in html
    assert "Volver al inicio" in html
    assert "Ver mi portfolio" in html


def test_custom_500_page_is_displayed(client: FlaskClient, app: Flask) -> None:
    """Comprueba que se muestra la página personalizada 500."""

    app.add_url_rule(
        "/test-error-500",
        view_func=lambda: abort(500)
    )

    response = client.get("/test-error-500")

    assert response.status_code == 500

    html = response.get_data(as_text=True)

    assert "ERROR 500" in html
    assert "¡Ups! Algo ha salido mal." in html
    assert "Volver al inicio" in html
    assert "Ver mi portfolio" in html


def test_custom_500_page_handles_unexpected_exceptions(
    client: FlaskClient,
    app: Flask
) -> None:
    """Comprueba que las excepciones inesperadas generan una página 500."""

    def trigger_unexpected_error():
        raise RuntimeError("Error interno de prueba")

    app.add_url_rule(
        "/test-unexpected-error",
        view_func=trigger_unexpected_error
    )

    # Evita que TestingConfig propague la excepción al cliente de pruebas.
    app.config["PROPAGATE_EXCEPTIONS"] = False

    response = client.get("/test-unexpected-error")

    assert response.status_code == 500

    html = response.get_data(as_text=True)

    assert "ERROR 500" in html
    assert "¡Ups! Algo ha salido mal." in html

    # No debe mostrarse información interna de la excepción.
    assert "Error interno de prueba" not in html
    assert "RuntimeError" not in html
    assert "Traceback" not in html


@pytest.mark.parametrize(
    "code",
    [403, 404, 429, 500]
)
def test_error_pages_can_be_previewed_in_debug_mode(
    client: FlaskClient,
    app: Flask,
    code: int
) -> None:
    """
    Comprueba que las páginas de error pueden previsualizarse
    cuando la aplicación está en modo debug.
    """

    app.config["DEBUG"] = True

    response = client.get(f"/preview-error/{code}")

    assert response.status_code == code

    html = response.get_data(as_text=True)

    assert f"ERROR {code}" in html


def test_error_preview_is_unavailable_when_debug_is_disabled(
    client: FlaskClient,
    app: Flask
) -> None:
    """
    Comprueba que la previsualización no está disponible
    cuando la aplicación no está en modo debug.
    """

    app.config["DEBUG"] = False

    response = client.get("/preview-error/404")

    assert response.status_code == 404

    html = response.get_data(as_text=True)

    assert "ERROR 404" in html


def test_error_preview_rejects_unsupported_codes(
    client: FlaskClient,
    app: Flask
) -> None:
    """
    Comprueba que no se pueden previsualizar códigos
    de error que no están permitidos.
    """

    app.config["DEBUG"] = True

    response = client.get("/preview-error/418")

    assert response.status_code == 404
