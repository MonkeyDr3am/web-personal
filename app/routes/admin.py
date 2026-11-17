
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
from app.models import User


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

    return render_template("admin/dashboard.html")
