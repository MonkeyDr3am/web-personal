
"""
Inicialización de la aplicación Flask.
"""

import os

from dotenv import load_dotenv
from flask import Flask

from app.extensions import db, migrate, login_manager, limiter, csrf
from app.commands import register_commands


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

    # Importar los modelos para registrarlos en SQLAlchemy.
    from app import models

    # Configurar Flask-Login.
    login_manager.login_view = "admin.login"
    login_manager.login_message = "Inicia sesión para acceder a esta página."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        """Recupera un usuario a partir de su identificador."""
        from app.models import User

        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    # Registrar las rutas públicas.
    from app.routes.main import main_bp
    app.register_blueprint(main_bp)

    # Registrar las rutas de administración.
    from app.routes.admin import admin_bp
    app.register_blueprint(admin_bp)

    # Registrar los comandos personalizados de terminal.
    register_commands(app)

    return app
