
"""
Inicialización de la aplicación Flask.
"""

from flask import Flask


def create_app():
    """
    Crea y configura la aplicación Flask.
    """

    app = Flask(__name__)

    # Registrar las rutas principales.
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)

    return app
