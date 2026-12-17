"""
Pruebas de las cabeceras de seguridad HTTP.
"""

from flask import Flask, abort
from flask.testing import FlaskClient


def test_security_headers_are_present(client: FlaskClient) -> None:
    """Comprueba que se envían las cabeceras de seguridad."""

    response = client.get("/")

    assert response.status_code == 200

    assert (
        response.headers.get("X-Content-Type-Options")
        == "nosniff"
    )

    assert (
        response.headers.get("X-Frame-Options")
        == "DENY"
    )

    assert (
        response.headers.get("Referrer-Policy")
        == "strict-origin-when-cross-origin"
    )

    assert (
        response.headers.get("Permissions-Policy")
        == "camera=(), microphone=(), geolocation=()"
    )

    assert (
        response.headers.get("X-Permitted-Cross-Domain-Policies")
        == "none"
    )

    # Las páginas públicas no deben recibir estas restricciones de caché.
    assert response.headers.get("Cache-Control") is None
    assert response.headers.get("Pragma") is None
    assert response.headers.get("Expires") is None


def test_csp_is_enabled_in_report_only_mode(client: FlaskClient) -> None:
    """Comprueba que CSP funciona en modo Report-Only."""

    response = client.get("/")

    csp = response.headers.get(
        "Content-Security-Policy-Report-Only"
    )

    assert csp is not None

    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "style-src 'self'" in csp
    assert "script-src-attr 'none'" in csp
    assert "style-src-attr 'none'" in csp
    assert "object-src 'none'" in csp
    assert "img-src 'self' data:" in csp
    assert "font-src 'none'" in csp
    assert "manifest-src 'self'" in csp

    # No debe existir todavía una política CSP de bloqueo.
    assert (
        response.headers.get("Content-Security-Policy")
        is None
    )


def test_csp_is_present_on_admin_login(client: FlaskClient) -> None:
    """Comprueba las cabeceras en la página de acceso administrativo."""

    response = client.get("/admin/login")

    assert response.status_code == 200

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("Cache-Control")
        == "no-store, no-cache, must-revalidate, max-age=0"
    )

    assert response.headers.get("Pragma") == "no-cache"
    assert response.headers.get("Expires") == "0"


def test_authenticated_admin_pages_disable_cache(authenticated_client: FlaskClient) -> None:
    """Comprueba que las páginas del administrador no se almacenan en caché."""

    response = authenticated_client.get("/admin/")

    assert response.status_code == 200

    assert (
        response.headers.get("Cache-Control")
        == "no-store, no-cache, must-revalidate, max-age=0"
    )

    assert response.headers.get("Pragma") == "no-cache"
    assert response.headers.get("Expires") == "0"


def test_custom_403_page_includes_security_headers(
    client: FlaskClient,
    app: Flask
) -> None:
    """Comprueba las cabeceras de seguridad en el error 403."""

    app.add_url_rule(
        "/test-security-error-403",
        view_func=lambda: abort(403)
    )

    response = client.get("/test-security-error-403")

    assert response.status_code == 403

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("X-Content-Type-Options")
        == "nosniff"
    )


def test_security_headers_are_present_on_not_found_response(client: FlaskClient) -> None:
    """Comprueba que las cabeceras también se envían en errores 404."""

    response = client.get("/pagina-inexistente")

    assert response.status_code == 404

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("X-Content-Type-Options")
        == "nosniff"
    )


def test_custom_429_page_includes_security_headers(
    client: FlaskClient,
    app: Flask
) -> None:
    """Comprueba las cabeceras de seguridad en el error 429."""

    app.add_url_rule(
        "/test-security-error-429",
        view_func=lambda: abort(429)
    )

    response = client.get("/test-security-error-429")

    assert response.status_code == 429

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("X-Content-Type-Options")
        == "nosniff"
    )


def test_custom_500_page_includes_security_headers(
    client: FlaskClient,
    app: Flask
) -> None:
    """Comprueba que el error 500 conserva las cabeceras de seguridad."""

    app.add_url_rule(
        "/test-security-error-500",
        view_func=lambda: abort(500)
    )

    response = client.get("/test-security-error-500")

    assert response.status_code == 500

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("X-Content-Type-Options")
        == "nosniff"
    )


def test_csp_can_be_switched_to_enforcing_mode(client: FlaskClient) -> None:
    """Comprueba que CSP puede activarse en modo de bloqueo real."""

    client.application.config["CSP_REPORT_ONLY"] = False

    response = client.get("/")

    assert (
        response.headers.get("Content-Security-Policy")
        is not None
    )

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is None
    )


def test_csp_defaults_to_report_only_mode(client: FlaskClient) -> None:
    """Comprueba que Report-Only es el modo predeterminado."""

    response = client.get("/")

    assert (
        response.headers.get("Content-Security-Policy-Report-Only")
        is not None
    )

    assert (
        response.headers.get("Content-Security-Policy")
        is None
    )


def test_hsts_is_not_enabled_during_testing(client: FlaskClient) -> None:
    """Comprueba que HSTS no se envía durante las pruebas."""

    client.application.config["HSTS_ENABLED"] = True

    response = client.get(
        "/",
        base_url="https://localhost"
    )

    assert (
        response.headers.get("Strict-Transport-Security")
        is None
    )


def test_hsts_is_enabled_for_secure_non_testing_requests(client: FlaskClient) -> None:
    """
    Comprueba que HSTS se activa cuando la aplicación
    no está en modo testing, HSTS está habilitado
    y la petición utiliza HTTPS.
    """

    app = client.application

    app.config["TESTING"] = False
    app.config["HSTS_ENABLED"] = True

    response = client.get(
        "/",
        base_url="https://localhost"
    )

    assert response.status_code == 200

    assert (
        response.headers.get("Strict-Transport-Security")
        == "max-age=31536000"
    )
