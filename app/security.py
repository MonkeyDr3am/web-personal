"""
Configuración centralizada de cabeceras de seguridad HTTP.
"""

from flask import Flask, request
from flask_login import current_user


def init_security(app: Flask) -> None:
    """
    Registra las cabeceras de seguridad para todas las respuestas Flask.
    """

    csp_policy = "; ".join([  # noqa: FLY002
        "default-src 'self'",
        "base-uri 'self'",
        "object-src 'none'",
        "frame-ancestors 'none'",
        "form-action 'self'",
        "script-src 'self'",
        "script-src-attr 'none'",
        "style-src 'self'",
        "style-src-attr 'none'",
        "img-src 'self' data:",
        "font-src 'none'",
        "connect-src 'self'",
        "media-src 'self'",
        "frame-src 'none'",
        "manifest-src 'self'",
        "worker-src 'self'",
    ])

    @app.after_request
    def add_security_headers(response):

        # Seleccionar el modo de aplicación de CSP.
        header_name = (
            "Content-Security-Policy-Report-Only"
            if app.config.get("CSP_REPORT_ONLY", True)
            else "Content-Security-Policy"
        )

        response.headers[header_name] = csp_policy

        # Evitar la interpretación incorrecta de tipos MIME.
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Impedir que la web se muestre dentro de un iframe.
        response.headers["X-Frame-Options"] = "DENY"

        # Controlar la información enviada mediante Referer.
        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        # Desactivar funciones del navegador que no necesitamos.
        response.headers["Permissions-Policy"] = (
            "camera=(), "
            "microphone=(), "
            "geolocation=()"
        )

        # Desactivar políticas de contenido cruzado de Adobe.
        response.headers["X-Permitted-Cross-Domain-Policies"] = "none"

        # HSTS: únicamente en producción y mediante HTTPS.
        if (
            not app.debug
            and not app.testing
            and app.config.get("HSTS_ENABLED", False)
            and request.is_secure
        ):
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000"
            )

        # Evitar que el navegador almacene páginas sensibles.
        if (
            current_user.is_authenticated
            or request.blueprint == "admin"
        ):
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, max-age=0"
            )
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        return response
