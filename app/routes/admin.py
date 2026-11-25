
"""
Rutas del panel de administración.
"""

from urllib.parse import urljoin, urlparse

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for
)
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db, limiter
from app.forms.auth import LoginForm
from app.forms.project import ProjectForm
from app.forms.badge import BadgeForm
from app.models import Project, Badge, Message, User


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def is_safe_redirect(target):
    """Comprueba que una redirección apunta al mismo sitio."""

    if not target:
        return False

    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))

    return (
        redirect_url.scheme in ("http", "https")
        and host_url.netloc == redirect_url.netloc
    )


def update_project_from_form(project, form):
    """Actualiza los datos de un proyecto a partir del formulario."""

    project.title = form.title.data.strip()
    project.description = form.description.data.strip()

    project.technologies = [
        technology.strip()
        for technology in (form.technologies.data or "").split(",")
        if technology.strip()
    ]

    project.github_url = (form.github_url.data or "").strip() or None
    project.demo_url = (form.demo_url.data or "").strip() or None
    project.image = (form.image.data or "").strip() or None
    project.category = (form.category.data or "").strip() or None
    project.featured = form.featured.data


def update_badge_from_form(badge, form):
    """Actualiza los datos de una insignia a partir del formulario."""

    badge.title = form.title.data.strip()
    badge.issuer = form.issuer.data.strip()

    badge.platform = (form.platform.data or "").strip() or None
    badge.badge_url = (form.badge_url.data or "").strip() or None
    badge.image_url = (form.image_url.data or "").strip() or None
    badge.category = (form.category.data or "").strip() or None

    badge.issued_at = form.issued_at.data


@admin_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    """Permite al administrador iniciar sesión."""

    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data.strip()

        user = User.query.filter_by(
            username=username,
            active=True
        ).first()

        if user and user.check_password(form.password.data):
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

    return render_template(
        "admin/messages.html",
        messages=messages_list
    )


@admin_bp.route("/messages/<int:message_id>")
@login_required
def view_message(message_id):
    """Muestra el contenido completo de un mensaje."""

    message = db.get_or_404(Message, message_id)

    return render_template(
        "admin/message_detail.html",
        message=message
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
    "/messages/<int:message_id>/delete",
    methods=["POST"]
)
@login_required
def delete_message(message_id):
    """Elimina un mensaje recibido."""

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
