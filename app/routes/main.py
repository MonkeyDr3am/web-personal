"""
Rutas principales de la página web.
"""

from flask import Blueprint, current_app, flash, redirect, render_template, url_for

from app.extensions import db, limiter
from app.forms import ContactForm
from app.models import Badge, CodeStat, Message, Project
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
        badges=badges_list,
        credly_url=current_app.config.get(
            "CREDLY_URL"
        )
    )



@main_bp.route("/about")
def about():
    """Muestra información sobre la web."""

    stats = CodeStat.query.order_by(
        CodeStat.bytes.desc()
    ).all()

    total_bytes = sum(
        language.bytes for language in stats
    )

    total_sloc = sum(
        language.sloc for language in stats
    )

    total_test_sloc = sum(
        language.test_sloc for language in stats
    )

    application_sloc = total_sloc - total_test_sloc

    code_stats = [
        {
            "name": language.name,
            "bytes": language.bytes,
            "sloc": language.sloc,
            "test_sloc": language.test_sloc,
            "color": language.color,
            "percentage": round(
                language.bytes / total_bytes * 100,
                1
            ) if total_bytes else 0
        }
        for language in stats
    ]

    return render_template(
        "about.html",
        active_page="about",
        code_stats=code_stats,
        total_bytes=total_bytes,
        total_sloc=total_sloc,
        total_test_sloc=total_test_sloc,
        application_sloc=application_sloc,
        repository_url=current_app.config.get(
            "GITHUB_REPOSITORY_URL"
        )
    )


@main_bp.route("/privacy")
def privacy():
    """Muestra la política de privacidad."""

    return render_template(
        "privacy.html",
        active_page="privacy",
        site_owner_name=current_app.config.get(
            "SITE_OWNER_NAME"
        ),
        site_url=current_app.config.get(
            "SITE_URL"
        ),
        public_email=current_app.config.get(
            "PUBLIC_EMAIL"
        )
    )


@main_bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def contact():
    """Muestra y procesa el formulario de contacto."""

    form = ContactForm()

    if form.validate_on_submit():
        new_message = Message(
            name=form.name.data,  # pyright: ignore[reportCallIssue]
            email=form.email.data,  # pyright: ignore[reportCallIssue]
            subject=form.subject.data,  # pyright: ignore[reportCallIssue]
            message=form.message.data,  # pyright: ignore[reportCallIssue]
            privacy_notice_acknowledged=form.privacy_notice_acknowledged.data  # pyright: ignore[reportCallIssue]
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
        try:
            email_sent = send_contact_notification(new_message)

        except Exception:
            current_app.logger.exception(
                "Error inesperado al enviar la notificación de contacto."
            )
            email_sent = False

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
        form=form,
        site_owner_name=current_app.config.get(
            "SITE_OWNER_NAME"
        ),
        public_email=current_app.config.get(
            "PUBLIC_EMAIL"
        )
    )
