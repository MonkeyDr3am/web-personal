
"""
Inicialización de la aplicación Flask.
"""

import os

from dotenv import load_dotenv
from flask import Flask

from app.extensions import db, migrate


def create_app():
    """
    Crea y configura la aplicación Flask.
    """

    # Cargar las variables de entorno.
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    # Cargar la configuración general.
    app.config.from_object("config.Config")

    # Crear la carpeta instance si no existe.
    os.makedirs(app.instance_path, exist_ok=True)

    # Inicializar las extensiones.
    db.init_app(app)

    # Importar los modelos para registrarlos en SQLAlchemy.
    from app import models

    migrate.init_app(app, db)

    # Registrar las rutas principales.
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)

    return app
