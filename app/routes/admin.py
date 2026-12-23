"""
Rutas del panel de administración.
"""

import calendar
import secrets
from datetime import UTC, datetime, timedelta
from typing import TypedDict
from urllib.parse import urljoin, urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, limiter
from app.forms import BadgeForm, LoginForm, ProjectForm
from app.models import Badge, Message, Project, User

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# Hash ficticio para evitar diferencias temporales
# cuando se intenta iniciar sesión con un usuario inexistente.
DUMMY_PASSWORD_HASH = generate_password_hash(
    secrets.token_urlsafe(32),
    method="scrypt:32768:8:1",
    salt_length=16
)


class MessageRetentionInfo(TypedDict):
    status: str
    deadline: datetime | None


def is_safe_redirect(target: str | None) -> bool:
    """Comprueba que una redirección apunta al mismo sitio."""

    if not target:
        return False

    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))

    return (
        redirect_url.scheme in ("http", "https")
        and host_url.netloc == redirect_url.netloc
    )


def update_project_from_form(project: Project, form: ProjectForm) -> None:
    """Actualiza los datos de un proyecto a partir del formulario."""

    project.title = form.title.data or ""
    project.description = form.description.data or ""

    project.technologies = [
        technology.strip()
        for technology in (form.technologies.data or "").split(",")
        if technology.strip()
    ]

    project.github_url = form.github_url.data or None
    project.demo_url = form.demo_url.data or None
    project.image = form.image.data or None
    project.category = form.category.data or None
    project.featured = form.featured.data


def update_badge_from_form(badge: Badge, form: BadgeForm) -> None:
    """Actualiza los datos de una insignia a partir del formulario."""

    badge.title = form.title.data or ""
    badge.issuer = form.issuer.data or ""

    badge.platform = form.platform.data or None
    badge.badge_url = form.badge_url.data or None
    badge.image = form.image.data or None
    badge.category = form.category.data or None

    badge.issued_at = form.issued_at.data


def normalize_datetime(value: datetime) -> datetime:
    """
    Normaliza una fecha a UTC.

    SQLite puede devolver fechas sin zona horaria aunque la columna
    esté declarada con timezone=True. En ese caso, se interpreta
    que la fecha está expresada en UTC.
    """

    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


def add_calendar_months(value: datetime, months: int) -> datetime:
    """
    Suma meses naturales a una fecha.

    Si el día no existe en el mes de destino, utiliza el último día
    de ese mes. Por ejemplo, del 31 de enero al 30 de abril.
    """

    month_index = value.month - 1 + months

    year = value.year + month_index // 12
    month = month_index % 12 + 1

    day = min(
        value.day,
        calendar.monthrange(year, month)[1]
    )

    return value.replace(
        year=year,
        month=month,
        day=day
    )


def get_message_retention_info(
    closed_at: datetime | None,
    now: datetime | None = None
) -> MessageRetentionInfo:
    """
    Calcula el estado de conservación de un mensaje.

    Estados posibles:
    - open: la consulta sigue abierta.
    - active: está dentro del plazo de conservación.
    - expiring: faltan 15 días o menos para cumplir el plazo.
    - expired: ya han transcurrido los tres meses.
    """

    if closed_at is None:
        return {
            "status": "open",
            "deadline": None
        }

    closed_at = normalize_datetime(closed_at)

    if now is None:
        now = datetime.now(UTC)
    else:
        now = normalize_datetime(now)

    deadline = add_calendar_months(closed_at, 3)

    if now >= deadline:
        status = "expired"
    elif deadline - now <= timedelta(days=15):
        status = "expiring"
    else:
        status = "active"

    return {
        "status": status,
        "deadline": deadline
    }


@admin_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    """Permite al administrador iniciar sesión."""

    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data or ""

        user = User.query.filter_by(
            username=username
        ).first()

        if user is not None:
            # Comprobar la contraseña incluso si la cuenta está inactiva.
            password_valid = user.check_password(password)
        else:
            # Realizar una comprobación ficticia si el usuario no existe.
            check_password_hash(
                DUMMY_PASSWORD_HASH,
                password
            )
            password_valid = False

        if user is not None and user.is_active and password_valid:
            login_user(user)

            flash("Has iniciado sesión correctamente.", "success")

            next_page = request.args.get("next")

            if next_page and is_safe_redirect(next_page):
                return redirect(next_page)

            return redirect(url_for("admin.dashboard"))

        flash("Nombre de usuario o contraseña incorrectos.", "danger")

    return render_template("admin/login.html", form=form)


@admin_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Cierra la sesión del administrador."""

    logout_user()

    flash("Has cerrado sesión.", "success")

    return redirect(url_for("admin.login"))


@admin_bp.route("/")
@login_required
def dashboard():
    """Muestra el panel principal de administración."""

    messages_count = Message.query.count()

    unread_messages_count = Message.query.filter_by(
        is_read=False
    ).count()

    return render_template(
        "admin/dashboard.html",
        messages_count=messages_count,
        unread_messages_count=unread_messages_count
    )


@admin_bp.route("/projects")
@login_required
def projects():
    """Muestra el listado de proyectos."""

    projects_list = Project.query.order_by(
        Project.updated_at.desc()
    ).all()

    return render_template(
        "admin/projects.html",
        projects=projects_list
    )


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
def create_project():
    """Permite crear un proyecto nuevo."""

    form = ProjectForm()

    if form.validate_on_submit():
        project = Project()

        update_project_from_form(project, form)

        try:
            db.session.add(project)
            db.session.commit()

            flash("El proyecto se ha creado correctamente.", "success")

            return redirect(url_for("admin.projects"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "No se pudo crear el proyecto."
            )

            flash(
                "Se ha producido un error al crear el proyecto.",
                "danger"
            )

    return render_template(
        "admin/project_form.html",
        form=form,
        page_title="Crear proyecto"
    )


@admin_bp.route(
    "/projects/<int:project_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_project(project_id):
    """Permite editar un proyecto existente."""

    project = db.get_or_404(Project, project_id)

    form = ProjectForm(obj=project)

    if request.method == "GET":
        form.technologies.data = ", ".join(
            project.technologies or []
        )

    if form.validate_on_submit():
        update_project_from_form(project, form)

        try:
            db.session.commit()

            flash("El proyecto se ha actualizado correctamente.", "success")

            return redirect(url_for("admin.projects"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "No se pudo actualizar el proyecto."
            )

            flash(
                "Se ha producido un error al actualizar el proyecto.",
                "danger"
            )

    return render_template(
        "admin/project_form.html",
        form=form,
        page_title="Editar proyecto"
    )


@admin_bp.route(
    "/projects/<int:project_id>/delete",
    methods=["POST"]
)
@login_required
def delete_project(project_id):
    """Elimina un proyecto existente."""

    project = db.get_or_404(Project, project_id)

    try:
        db.session.delete(project)
        db.session.commit()

        flash("El proyecto se ha eliminado correctamente.", "success")

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudo eliminar el proyecto."
        )

        flash(
            "Se ha producido un error al eliminar el proyecto.",
            "danger"
        )

    return redirect(url_for("admin.projects"))


@admin_bp.route("/badges")
@login_required
def badges():
    """Muestra el listado de insignias y certificaciones."""

    badges_list = Badge.query.order_by(
        Badge.issued_at.desc(),
        Badge.created_at.desc()
    ).all()

    return render_template(
        "admin/badges.html",
        badges=badges_list
    )


@admin_bp.route("/badges/new", methods=["GET", "POST"])
@login_required
def create_badge():
    """Permite crear una insignia nueva."""

    form = BadgeForm()

    if form.validate_on_submit():
        badge = Badge()

        update_badge_from_form(badge, form)

        try:
            db.session.add(badge)
            db.session.commit()

            flash(
                "La insignia se ha creado correctamente.",
                "success"
            )

            return redirect(url_for("admin.badges"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "No se pudo crear la insignia."
            )

            flash(
                "Se ha producido un error al crear la insignia.",
                "danger"
            )

    return render_template(
        "admin/badge_form.html",
        form=form,
        page_title="Crear insignia"
    )


@admin_bp.route(
    "/badges/<int:badge_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_badge(badge_id):
    """Permite editar una insignia existente."""

    badge = db.get_or_404(Badge, badge_id)

    form = BadgeForm(obj=badge)

    if form.validate_on_submit():
        update_badge_from_form(badge, form)

        try:
            db.session.commit()

            flash(
                "La insignia se ha actualizado correctamente.",
                "success"
            )

            return redirect(url_for("admin.badges"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "No se pudo actualizar la insignia."
            )

            flash(
                "Se ha producido un error al actualizar la insignia.",
                "danger"
            )

    return render_template(
        "admin/badge_form.html",
        form=form,
        page_title="Editar insignia"
    )


@admin_bp.route(
    "/badges/<int:badge_id>/delete",
    methods=["POST"]
)
@login_required
def delete_badge(badge_id):
    """Permite eliminar una insignia existente."""

    badge = db.get_or_404(Badge, badge_id)

    try:
        db.session.delete(badge)
        db.session.commit()

        flash(
            "La insignia se ha eliminado correctamente.",
            "success"
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudo eliminar la insignia."
        )

        flash(
            "Se ha producido un error al eliminar la insignia.",
            "danger"
        )

    return redirect(url_for("admin.badges"))


@admin_bp.route("/messages")
@login_required
def messages():
    """Muestra el listado de mensajes recibidos."""

    messages_list = Message.query.order_by(
        Message.created_at.desc()
    ).all()

    now = datetime.now(UTC)

    # Calcula el estado de conservación de cada mensaje.
    message_retention = {
        message.id: get_message_retention_info(
            message.closed_at,
            now
        )
        for message in messages_list
    }

    # Cuenta los mensajes cuyo plazo de conservación ha terminado.
    expired_messages_count = sum(
        1
        for info in message_retention.values()
        if info["status"] == "expired"
    )

    return render_template(
        "admin/messages.html",
        messages=messages_list,
        message_retention=message_retention,
        expired_messages_count=expired_messages_count
    )


@admin_bp.route("/messages/<int:message_id>")
@login_required
def view_message(message_id):
    """Muestra el contenido completo de un mensaje."""

    message = db.get_or_404(Message, message_id)

    retention_info = get_message_retention_info(
        message.closed_at
    )

    return render_template(
        "admin/message_detail.html",
        message=message,
        retention_info=retention_info
    )


@admin_bp.route(
    "/messages/<int:message_id>/toggle-read",
    methods=["POST"]
)
@login_required
def toggle_message_read(message_id):
    """Cambia el estado de lectura de un mensaje."""

    message = db.get_or_404(Message, message_id)

    try:
        message.is_read = not message.is_read
        db.session.commit()

        if message.is_read:
            flash(
                "El mensaje se ha marcado como leído.",
                "success"
            )
        else:
            flash(
                "El mensaje se ha marcado como no leído.",
                "success"
            )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudo actualizar el estado del mensaje."
        )

        flash(
            "Se ha producido un error al actualizar el mensaje.",
            "danger"
        )

    return redirect(
        url_for("admin.view_message", message_id=message.id)
    )


@admin_bp.route(
    "/messages/<int:message_id>/toggle-closed",
    methods=["POST"]
)
@login_required
def toggle_message_closed(message_id):
    """Cierra o reabre la consulta asociada a un mensaje."""

    message = db.get_or_404(Message, message_id)

    try:
        if message.closed_at is None:
            message.closed_at = datetime.now(UTC)
            success_message = "La consulta se ha cerrado correctamente."
        else:
            message.closed_at = None
            success_message = "La consulta se ha reabierto correctamente."

        db.session.commit()

        flash(success_message, "success")

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudo cambiar el estado de cierre del mensaje."
        )

        flash(
            "Se ha producido un error al cambiar el estado de la consulta.",
            "danger"
        )

    return redirect(
        url_for("admin.view_message", message_id=message.id)
    )


@admin_bp.route(
    "/messages/delete-expired",
    methods=["POST"]
)
@login_required
def delete_expired_messages():
    """
    Elimina manualmente los mensajes cuyo plazo de conservación
    de tres meses ha terminado.

    Las consultas abiertas nunca se incluyen en esta eliminación.
    """

    now = datetime.now(UTC)

    try:
        # Solo se consultan mensajes que tienen fecha de cierre.
        closed_messages = Message.query.filter(
            Message.closed_at.is_not(None)
        ).all()

        expired_messages = [
            message
            for message in closed_messages
            if get_message_retention_info(
                message.closed_at,
                now
            )["status"] == "expired"
        ]

        if not expired_messages:
            flash(
                "No hay mensajes cuyo plazo de conservación haya terminado.",
                "info"
            )

            return redirect(url_for("admin.messages"))

        deleted_count = len(expired_messages)

        for message in expired_messages:
            db.session.delete(message)

        db.session.commit()

        flash(
            f"Se han eliminado {deleted_count} mensajes caducados correctamente.",
            "success"
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudieron eliminar los mensajes caducados."
        )

        flash(
            "Se ha producido un error al eliminar los mensajes caducados.",
            "danger"
        )

    return redirect(url_for("admin.messages"))


@admin_bp.route(
    "/messages/<int:message_id>/delete",
    methods=["POST"]
)
@login_required
def delete_message(message_id):
    """Elimina individualmente un mensaje recibido."""

    message = db.get_or_404(Message, message_id)

    try:
        db.session.delete(message)
        db.session.commit()

        flash(
            "El mensaje se ha eliminado correctamente.",
            "success"
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "No se pudo eliminar el mensaje."
        )

        flash(
            "Se ha producido un error al eliminar el mensaje.",
            "danger"
        )

    return redirect(url_for("admin.messages"))
