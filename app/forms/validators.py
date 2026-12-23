"""
Validadores personalizados comunes para los formularios.
"""

import re
from pathlib import PurePosixPath

from wtforms.validators import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".avif"
}


def reject_control_characters(_form, field) -> None:
    """
    Rechaza caracteres de control en campos de una sola línea.
    """

    if any(
        ord(char) < 32 or ord(char) == 127
        for char in field.data
    ):
        raise ValidationError(
            "El campo contiene caracteres no permitidos."
        )


def validate_local_image_path(_form, field, prefix) -> None:
    """
    Comprueba que una imagen utilice una ruta relativa válida
    dentro de la carpeta permitida.
    """

    value = field.data

    # El campo es opcional.
    if not value:
        return

    if not value.startswith(prefix) or "\\" in value:
        raise ValidationError(
            f"La imagen debe ser una ruta relativa dentro de {prefix}."
        )

    filename = value[len(prefix):]

    # Solo se permite un nombre de archivo, sin subdirectorios
    # ni segmentos que puedan modificar la ruta.
    if (
        not filename
        or "/" in filename
        or filename in {".", ".."}
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", filename)
    ):
        raise ValidationError(
            f"Introduce una ruta de imagen válida dentro de {prefix}."
        )

    # Comprobamos que el archivo tenga una extensión de imagen admitida.
    extension = PurePosixPath(filename).suffix.lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "La imagen debe tener un formato válido: "
            "PNG, JPG, JPEG, WEBP, GIF o AVIF."
        )
