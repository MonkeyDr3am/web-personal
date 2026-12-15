"""
Filtros comunes para normalizar los datos de los formularios.
"""


def strip_filter(value: str | None) -> str | None:
    """Elimina los espacios exteriores cuando el valor es una cadena."""

    if isinstance(value, str):
        return value.strip()

    return value
