
"""
Rutas principales de la página web.
"""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    url_for
)

from app.extensions import db
from app.forms.contact import ContactForm
from app.models import Badge, Message, Project
from app.services.email import send_contact_notification


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Muestra la página de inicio."""

    return render_template(
        "index.html",
        active_page="home"
    )


@main_bp.route("/portfolio")
def portfolio():
    """Muestra los proyectos publicados."""

    projects = Project.query.order_by(
        Project.featured.desc(),
        Project.updated_at.desc()
    ).all()

    return render_template(
        "portfolio.html",
        active_page="portfolio",
        projects=projects
    )


@main_bp.route("/badges")
def badges():
    """Muestra las insignias y certificaciones."""

    badges_list = Badge.query.order_by(
        Badge.issued_at.desc(),
        Badge.created_at.desc()
    ).all()

    return render_template(
        "badges.html",
        active_page="badges",
        badges=badges_list
    )


@main_bp.route("/about")
def about():
    """Muestra información sobre la web."""

    return render_template(
        "about.html",
        active_page="about"
    )


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Muestra y procesa el formulario de contacto."""

    form = ContactForm()

    if form.validate_on_submit():
        new_message = Message(
            name=form.name.data.strip(),
            email=form.email.data.strip(),
            subject=form.subject.data.strip(),
            message=form.message.data.strip()
        )

        # Guardar primero el mensaje en SQLite.
        try:
            db.session.add(new_message)
            db.session.commit()

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Error al guardar un mensaje de contacto en SQLite."
            )

            flash(
                "No ha sido posible guardar tu mensaje. "
                "Inténtalo de nuevo más tarde.",
                "danger"
            )

            return redirect(url_for("main.contact"))

        # Intentar enviar la notificación mediante Resend.
        email_sent = send_contact_notification(new_message)

        # Actualizar el estado del correo en SQLite.
        new_message.email_status = (
            "sent" if email_sent else "failed"
        )

        try:
            db.session.commit()

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "No se pudo actualizar el estado del correo "
                "del mensaje de contacto."
            )

        # Informar al usuario del resultado.
        if email_sent:
            flash(
                "Tu mensaje se ha enviado correctamente. "
                "Gracias por contactar conmigo.",
                "success"
            )
        else:
            flash(
                "Tu mensaje se ha guardado correctamente, "
                "pero no se ha podido enviar la notificación. "
                "No te preocupes, el mensaje ha quedado registrado.",
                "warning"
            )

        return redirect(url_for("main.contact"))

    return render_template(
        "contact.html",
        active_page="contact",
        form=form
    )
