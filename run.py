"""
Punto de entrada para ejecutar la aplicación web.
"""

from app import create_app
from config import DevelopmentConfig

# Desarrollo local:
# Utiliza DevelopmentConfig para ejecutar la aplicación en tu equipo.
#
# Producción:
# No utilices este archivo para iniciar la aplicación.
# Configura un servidor WSGI y utiliza create_app() con la configuración
# base (Config), que mantiene DEBUG desactivado.

app = create_app(DevelopmentConfig)


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config["DEBUG"]
    )
