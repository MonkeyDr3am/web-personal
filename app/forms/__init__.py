"""
Formularios de la aplicación.
"""

from app.forms.auth import LoginForm
from app.forms.badge import BadgeForm
from app.forms.contact import ContactForm
from app.forms.project import ProjectForm

__all__ = [
    "BadgeForm",
    "ContactForm",
    "LoginForm",
    "ProjectForm"
]
