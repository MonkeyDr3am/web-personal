
"""
Rutas principales de la página web.
"""

from flask import Blueprint, render_template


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
    """Muestra la página de proyectos."""

    return render_template(
        "portfolio.html",
        active_page="portfolio"
    )


@main_bp.route("/badges")
def badges():
    """Muestra las insignias y certificaciones."""

    return render_template(
        "badges.html",
        active_page="badges"
    )


@main_bp.route("/about")
def about():
    """Muestra información sobre la web."""

    return render_template(
        "about.html",
        active_page="about"
    )


@main_bp.route("/contact")
def contact():
    """Muestra la página de contacto."""

    return render_template(
        "contact.html",
        active_page="contact"
    )
