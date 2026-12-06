
"""
Pruebas de las rutas públicas principales.
"""

import pytest

from app.extensions import get_client_ip


@pytest.mark.parametrize(
    "route",
    [
        "/",
        "/portfolio",
        "/badges",
        "/about",
        "/contact"
    ]
)
def test_public_pages_return_200(client, route):
    """
    Comprueba que todas las páginas públicas
    responden correctamente mediante GET.
    """

    response = client.get(route)

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_portfolio_page_without_projects(client):
    """
    Comprueba que el portfolio se muestra correctamente
    cuando todavía no existen proyectos publicados.
    """

    response = client.get("/portfolio")

    assert response.status_code == 200


def test_badges_page_without_badges(client):
    """
    Comprueba que la página de insignias se muestra
    correctamente cuando no existen insignias publicadas.
    """

    response = client.get("/badges")

    assert response.status_code == 200


# ============================================================
# CARGADOR DE USUARIOS DE FLASK-LOGIN
# ============================================================

def test_user_loader_returns_none_for_invalid_id(app):
    with app.app_context():
        user_loader = app.login_manager.user_callback

        assert user_loader("invalid") is None
        assert user_loader(None) is None


# ============================================================
# VALIDACIÓN DE SEGURIDAD
# ============================================================

def test_app_does_not_start_without_secret_key():
    from app import create_app
    from config import TestingConfig

    class MissingSecretKeyConfig(TestingConfig):
        SECRET_KEY = None

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(MissingSecretKeyConfig)


# ============================================================
# DETECCIÓN DE LA IP DEL CLIENTE
# ============================================================

def test_get_client_ip_uses_remote_addr_when_proxy_is_untrusted(app):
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


def test_get_client_ip_uses_x_real_ip_when_proxy_is_trusted(app):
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
    app,
    forwarded_ip
):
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
