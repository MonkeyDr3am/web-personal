"""
Inicialización de la aplicación Flask.
"""

import os

from dotenv import load_dotenv
from flask import Flask, abort, current_app, render_template

from app.commands import register_commands
from app.extensions import csrf, db, limiter, login_manager, migrate
from app.models import User
from app.security import init_security


def create_app(config_object=None):
    """
    Crea y configura la aplicación Flask.

    Permite seleccionar una configuración específica,
    por ejemplo, la configuración de pruebas.
    """

    # Cargar las variables de entorno.
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    # Cargar la configuración indicada o utilizar la general.
    app.config.from_object(config_object or "config.Config")

    # Inicializar las cabeceras de seguridad.
    init_security(app)

    # Comprobar que existe una clave secreta segura.
    secret_key = app.config.get("SECRET_KEY")

    if not isinstance(secret_key, str) or not secret_key.strip():
        raise RuntimeError(
            "La aplicación no puede iniciarse sin una SECRET_KEY configurada."
        )

    # Crear la carpeta instance si no existe.
    os.makedirs(app.instance_path, exist_ok=True)

    # Inicializar las extensiones.
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    limiter.init_app(app)
    csrf.init_app(app)

    # Configurar Flask-Login.
    login_manager.login_view = "admin.login" # pyright: ignore[reportAttributeAccessIssue]
    login_manager.login_message = "Inicia sesión para acceder a esta página."
    login_manager.login_message_category = "warning"
    login_manager.session_protection = "strong"

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        """Recupera un usuario activo a partir de su identificador."""

        try:
            user = db.session.get(User, int(user_id))

            if user is None or not user.is_active:
                return None

            return user

        except (ValueError, TypeError):
            return None

    # Registrar las rutas públicas.
    from app.routes.main import main_bp
    app.register_blueprint(main_bp)

    # Registrar las rutas de administración.
    from app.routes.admin import admin_bp
    app.register_blueprint(admin_bp)

    # Páginas de errores personalizadas
    @app.errorhandler(403)
    def forbidden(_error):
        """Muestra la página personalizada para errores 403."""
        return render_template("403.html"), 403


    @app.errorhandler(404)
    def page_not_found(_error):
        """Muestra la página personalizada para errores 404."""
        return render_template("404.html"), 404


    @app.errorhandler(429)
    def too_many_requests(_error):
        """Muestra la página personalizada para errores 429."""
        return render_template("429.html"), 429


    @app.errorhandler(500)
    def internal_server_error(_error):
        """Muestra la página personalizada para errores internos."""
        return render_template("500.html"), 500


    # Ruta para previsualizar las páginas de error en desarrollo.
    @app.route("/preview-error/<int:code>")
    def preview_error(code):
        """Permite visualizar las plantillas de error en desarrollo."""
        if not current_app.debug or code not in {403, 404, 429, 500}:
            abort(404)

        return render_template(f"{code}.html"), code


    # Registrar los comandos personalizados de terminal.
    register_commands(app)

    return app
