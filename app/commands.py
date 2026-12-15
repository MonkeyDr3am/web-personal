"""
Comandos de terminal para administrar la aplicación.
"""

import click
from flask import Flask, current_app

from app.extensions import db
from app.models import User


def register_commands(app: Flask) -> None:
    """Registra los comandos personalizados de Flask."""

    @app.cli.command("create-admin")
    def create_admin():
        """Crea la única cuenta inicial de administración."""

        # Evitar la creación de varias cuentas de administrador.
        if User.query.first() is not None:
            click.echo(
                "Ya existe una cuenta de usuario. "
                "No se ha creado ninguna cuenta nueva."
            )
            return

        username = click.prompt(
            "Nombre de usuario",
            type=str
        ).strip()

        if not username or len(username) > 80:
            raise click.ClickException(
                "El nombre debe tener entre 1 y 80 caracteres."
            )

        if User.query.filter_by(username=username).first():
            raise click.ClickException(
                "Ese nombre de usuario ya está registrado."
            )

        password = click.prompt(
            "Contraseña (mínimo 12 caracteres)",
            hide_input=True,
            confirmation_prompt=True
        )

        if len(password) < 12:
            raise click.ClickException(
                "La contraseña debe tener al menos 12 caracteres."
            )

        user = User(
            username=username, # pyright: ignore[reportCallIssue]
            active=True # pyright: ignore[reportCallIssue]
        )

        user.set_password(password)

        try:
            db.session.add(user)
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "No se pudo crear la cuenta de administración."
            )
            raise click.ClickException(
                "Se ha producido un error al crear el usuario."
            )

        click.echo(
            f"La cuenta de administración '{username}' se ha creado correctamente."
        )
