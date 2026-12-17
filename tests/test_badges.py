"""
Pruebas de las rutas públicas y de administración de insignias.
"""

import re
from datetime import date
from types import SimpleNamespace

import pytest
from flask.testing import FlaskClient
from flask_sqlalchemy import SQLAlchemy

from app.forms.badge import validate_badge_image
from app.models import Badge


def get_csrf_token(client: FlaskClient, url: str) -> str:
    """
    Obtiene el token CSRF de un formulario HTML.

    Mantiene activa la protección CSRF durante las pruebas.
    """

    response = client.get(url)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        html
    )

    assert match is not None, (
        f"No se ha encontrado el token CSRF en {url}."
    )

    return match.group(1)


@pytest.fixture
def sample_badge(database: SQLAlchemy) -> int:
    """
    Crea una insignia de ejemplo en la base de datos de pruebas.
    """

    badge = Badge(
        title="Insignia de prueba", # pyright: ignore[reportCallIssue]
        issuer="Entidad de prueba", # pyright: ignore[reportCallIssue]
        platform="Coursera", # pyright: ignore[reportCallIssue]
        badge_url="https://example.com/badge", # pyright: ignore[reportCallIssue]
        image="img/badges/badge.png", # pyright: ignore[reportCallIssue]
        category="Programación", # pyright: ignore[reportCallIssue]
        issued_at=date(2026, 1, 15) # pyright: ignore[reportCallIssue]
    )

    database.session.add(badge)
    database.session.commit()

    return badge.id


def force_commit_failure(monkeypatch: pytest.MonkeyPatch, database: SQLAlchemy) -> None:
    """
    Simula un error al confirmar una transacción
    en la base de datos.
    """

    session = database.session()

    def fail_commit():
        raise RuntimeError("Error simulado al guardar.")

    monkeypatch.setattr(session, "commit", fail_commit)


# ============================================================
# INSIGNIAS PÚBLICAS
# ============================================================

def test_badges_displays_existing_badges(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que las insignias guardadas aparecen
    en la página pública de insignias.
    """

    badge = Badge(
        title="Insignia pública", # pyright: ignore[reportCallIssue]
        issuer="Coursera", # pyright: ignore[reportCallIssue]
        platform="Coursera", # pyright: ignore[reportCallIssue]
        category="Programación", # pyright: ignore[reportCallIssue]
        issued_at=date(2026, 1, 15) # pyright: ignore[reportCallIssue]
    )

    database.session.add(badge)
    database.session.commit()

    response = client.get("/badges")

    assert response.status_code == 200
    assert b"Insignia p" in response.data


def test_badges_displays_newest_issued_first(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que las insignias se ordenan por fecha
    de expedición, mostrando primero las más recientes.
    """

    old_badge = Badge(
        title="Insignia antigua", # pyright: ignore[reportCallIssue]
        issuer="Coursera", # pyright: ignore[reportCallIssue]
        issued_at=date(2024, 1, 10) # pyright: ignore[reportCallIssue]
    )

    new_badge = Badge(
        title="Insignia reciente", # pyright: ignore[reportCallIssue]
        issuer="Coursera", # pyright: ignore[reportCallIssue]
        issued_at=date(2026, 5, 20) # pyright: ignore[reportCallIssue]
    )

    database.session.add_all([
        old_badge,
        new_badge
    ])

    database.session.commit()

    response = client.get("/badges")

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Insignia reciente") < html.index(
        "Insignia antigua"
    )


def test_badges_displays_local_badge_image(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que las imágenes locales de las insignias
    se muestran correctamente en la página pública.
    """

    badge = Badge(
        title="Insignia con imagen local", # pyright: ignore[reportCallIssue]
        issuer="Coursera", # pyright: ignore[reportCallIssue]
        image="img/badges/badge.png", # pyright: ignore[reportCallIssue]
        issued_at=date(2026, 1, 15) # pyright: ignore[reportCallIssue]
    )

    database.session.add(badge)
    database.session.commit()

    response = client.get("/badges")

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert (
        '/static/img/badges/badge.png'
        in html
    )


# ============================================================
# ACCESO Y PERMISOS
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/badges",
        "/admin/badges/new"
    ]
)
def test_badge_admin_routes_require_authentication(
    client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que las rutas administrativas de insignias
    requieren iniciar sesión.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_badges(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador autenticado
    puede acceder al listado de insignias.
    """

    response = authenticated_client.get("/admin/badges")

    assert response.status_code == 200


def test_authenticated_admin_can_access_new_badge_form(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador puede abrir
    el formulario de creación de insignias.
    """

    response = authenticated_client.get(
        "/admin/badges/new"
    )

    assert response.status_code == 200


# ============================================================
# REPRESENTACIÓN DE INSIGNIAS
# ============================================================

def test_badge_repr() -> None:
    """Comprueba la representación textual de Badge."""

    badge = Badge(title="Python") # pyright: ignore[reportCallIssue]

    assert repr(badge) == "<Badge Python>"


# ============================================================
# CREACIÓN DE INSIGNIAS
# ============================================================

@pytest.mark.usefixtures("database")
def test_create_badge_saves_data_correctly(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que se puede crear una insignia y que sus datos
    se almacenan correctamente en la base de datos.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Nueva insignia",
            "issuer": "Coursera",
            "platform": "Coursera",
            "badge_url": "https://example.com/new-badge",
            "image": "img/badges/new-badge.png",
            "category": "Desarrollo web",
            "issued_at": "2026-03-15",
            "submit": "Guardar"
        }
    )

    badge = Badge.query.filter_by(
        title="Nueva insignia"
    ).first()

    assert response.status_code == 302
    assert badge is not None
    assert badge.issuer == "Coursera"
    assert badge.platform == "Coursera"
    assert badge.badge_url == "https://example.com/new-badge"
    assert badge.image == "img/badges/new-badge.png"
    assert badge.category == "Desarrollo web"
    assert badge.issued_at == date(2026, 3, 15)


@pytest.mark.usefixtures("database")
def test_create_badge_normalizes_optional_fields(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que los espacios y campos opcionales vacíos
    se procesan correctamente al crear una insignia.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": " Nueva insignia ",
            "issuer": " Coursera ",
            "platform": "",
            "badge_url": "",
            "image": "",
            "category": "",
            "issued_at": "",
            "submit": "Guardar"
        }
    )

    badge = Badge.query.filter_by(
        title="Nueva insignia"
    ).first()

    assert response.status_code == 302
    assert badge is not None
    assert badge.issuer == "Coursera"
    assert badge.platform is None
    assert badge.badge_url is None
    assert badge.image is None
    assert badge.category is None
    assert badge.issued_at is None


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    "form_data",
    [
        {
            "title": "",
            "issuer": "Coursera"
        },
        {
            "title": "Insignia válida",
            "issuer": ""
        },
        {
            "title": "A" * 201,
            "issuer": "Coursera"
        },
        {
            "title": "Insignia válida",
            "issuer": "A" * 151
        }
    ]
)
def test_create_badge_rejects_invalid_required_fields(
    authenticated_client: FlaskClient,
    form_data: dict[str, str]
) -> None:
    """
    Comprueba que el formulario rechaza títulos o emisores
    vacíos y valores que superan su longitud máxima.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            **form_data,
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


@pytest.mark.usefixtures("database")
def test_create_badge_rejects_invalid_urls(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que el formulario rechaza URL incorrectas
    para la insignia.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Insignia con URL incorrecta",
            "issuer": "Coursera",
            "badge_url": "esto-no-es-una-url",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    "image",
    [
        # No se permiten URL externas.
        "https://example.com/badge.png",

        # No se permiten rutas fuera del directorio autorizado.
        "img/other/badge.png",

        # No se permiten rutas absolutas.
        "/img/badges/badge.png",

        # No se permiten segmentos de navegación.
        "img/badges/../badge.png",

        # No se permiten subdirectorios.
        "img/badges/subfolder/badge.png",

        # No se permiten barras invertidas.
        "img/badges\\badge.png",

        # No se permiten extensiones no admitidas.
        "img/badges/badge.svg"
    ]
)
def test_create_badge_rejects_invalid_image_paths(
    authenticated_client: FlaskClient,
    image: str
) -> None:
    """
    Comprueba que el formulario rechaza rutas de imágenes
    que no cumplen las condiciones de seguridad.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Insignia con imagen incorrecta",
            "issuer": "Coursera",
            "platform": "Coursera",
            "badge_url": "https://example.com/badge",
            "image": image,
            "category": "Programación",
            "issued_at": "2026-01-15",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


@pytest.mark.usefixtures("database")
def test_create_badge_rejects_invalid_date(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que el formulario rechaza una fecha
    que no cumple el formato esperado.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Insignia con fecha incorrecta",
            "issuer": "Coursera",
            "issued_at": "fecha incorrecta",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        # Nombre.
        ("title", "Insignia\nmaliciosa"),
        ("title", "Insignia\r\nmaliciosa"),
        ("title", "Insignia\tde prueba"),

        # Organización emisora.
        ("issuer", "Entidad\nmaliciosa"),
        ("issuer", "Entidad\r\nmaliciosa"),
        ("issuer", "Entidad\temisora"),

        # Plataforma.
        ("platform", "Coursera\nmalicioso"),
        ("platform", "Coursera\r\nmalicioso"),
        ("platform", "Coursera\tprueba"),

        # URL de la insignia.
        ("badge_url", "https://\nexample.com/badge"),
        ("badge_url", "https://example.com\r\n/badge"),

        # Ruta local de la imagen.
        ("image", "img/badges\n/badge.png"),
        ("image", "img/badges/\r\nbadge.png"),
        ("image", "img/badges/badge\t.png"),

        # Categoría.
        ("category", "Programación\nmaliciosa"),
        ("category", "Programación\r\nmaliciosa"),
        ("category", "Programación\tweb")
    ]
)
def test_badge_rejects_control_characters(
    authenticated_client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que se rechazan caracteres de control
    en los campos de texto del formulario de insignias.
    """

    csrf_token = get_csrf_token(authenticated_client, "/admin/badges/new")

    data = {
        "title": "Insignia de prueba",
        "issuer": "Entidad de prueba",
        "platform": "Coursera",
        "badge_url": "https://example.com/badge",
        "image": "img/badges/badge.png",
        "category": "Programación",
        "issued_at": "2026-01-15",
        "csrf_token": csrf_token,
        "submit": "Guardar insignia"
    }

    data[field] = value

    response = authenticated_client.post(
        "/admin/badges/new",
        data=data
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0
    assert b"El campo contiene caracteres no permitidos." in response.data


# ============================================================
# EDICIÓN DE INSIGNIAS
# ============================================================

def test_edit_badge_updates_data_correctly(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_badge: int
) -> None:
    """
    Comprueba que un administrador puede modificar
    correctamente una insignia existente.
    """

    url = f"/admin/badges/{sample_badge}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "Insignia modificada",
            "issuer": "IBM",
            "platform": "Coursera",
            "badge_url": "https://example.com/updated-badge",
            "image": "img/badges/updated-badge.png",
            "category": "Inteligencia artificial",
            "issued_at": "2026-06-10",
            "submit": "Guardar"
        }
    )

    badge = database.session.get(
        Badge,
        sample_badge
    )

    assert response.status_code == 302
    assert badge is not None
    assert badge.title == "Insignia modificada"
    assert badge.issuer == "IBM"
    assert badge.platform == "Coursera"
    assert badge.badge_url == (
        "https://example.com/updated-badge"
    )
    assert badge.image == "img/badges/updated-badge.png"
    assert badge.category == "Inteligencia artificial"
    assert badge.issued_at == date(2026, 6, 10)


def test_edit_badge_rejects_invalid_data(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_badge: int
) -> None:
    """
    Comprueba que un formulario de edición inválido
    no modifica los datos existentes.
    """

    url = f"/admin/badges/{sample_badge}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "",
            "issuer": "IBM",
            "submit": "Guardar"
        }
    )

    badge = database.session.get(
        Badge,
        sample_badge
    )

    assert response.status_code == 200
    assert badge is not None
    assert badge.title == "Insignia de prueba"
    assert badge.issuer == "Entidad de prueba"


# ============================================================
# ELIMINACIÓN DE INSIGNIAS
# ============================================================

def test_delete_badge(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_badge: int
) -> None:
    """
    Comprueba que un administrador puede eliminar
    una insignia mediante una petición POST.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        f"/admin/badges/{sample_badge}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    badge = database.session.get(
        Badge,
        sample_badge
    )

    assert response.status_code == 302
    assert badge is None


# ============================================================
# RECURSOS INEXISTENTES
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/badges/999999/edit",
        "/admin/badges/999999/delete"
    ]
)
def test_nonexistent_badge_returns_404(
    authenticated_client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que se obtiene un error 404 al intentar
    acceder a una insignia que no existe.
    """

    if route.endswith("/delete"):
        csrf_token = get_csrf_token(
            authenticated_client,
            "/admin/badges/new"
        )

        response = authenticated_client.post(
            route,
            data={
                "csrf_token": csrf_token
            }
        )
    else:
        response = authenticated_client.get(route)

    assert response.status_code == 404


# ============================================================
# VALIDACIÓN DE SEGURIDAD
# ============================================================

def test_validate_badge_image_accepts_relative_path() -> None:
    """
    Comprueba que el validador acepta una ruta relativa
    válida para la imagen de una insignia.
    """

    field = SimpleNamespace(
        data="img/badges/insignia.png"
    )

    validate_badge_image(None, field)


def test_validate_badge_image_accepts_empty_value() -> None:
    """
    Comprueba que el validador permite dejar vacía
    la imagen de una insignia.
    """

    field = SimpleNamespace(data="")

    validate_badge_image(None, field)


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("badge_url", "javascript:alert(1)"),
        ("badge_url", "data:text/html,test")
    ]
)
def test_create_badge_rejects_dangerous_url_schemes(
    authenticated_client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que las URL de insignias solo admiten
    los protocolos HTTP y HTTPS.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Insignia con URL peligrosa",
            "issuer": "Coursera",
            field: value,
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


@pytest.mark.parametrize(
    "csrf_token",
    [
        None,
        "token-invalido"
    ],
    ids=[
        "sin-token",
        "token-invalido"
    ]
)
@pytest.mark.parametrize(
    "operation",
    [
        "create",
        "edit",
        "delete"
    ]
)
def test_badge_mutations_reject_invalid_csrf(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_badge: int,
    operation: str,
    csrf_token: str | None
) -> None:
    """
    Comprueba que crear, editar y eliminar insignias
    rechaza las peticiones sin un token CSRF válido.
    """

    if operation == "create":
        url = "/admin/badges/new"
        data = {
            "title": "Insignia no autorizada",
            "issuer": "Coursera"
        }

    elif operation == "edit":
        url = f"/admin/badges/{sample_badge}/edit"
        data = {
            "title": "Insignia modificada",
            "issuer": "IBM"
        }

    else:
        url = f"/admin/badges/{sample_badge}/delete"
        data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        url,
        data=data
    )

    badge = database.session.get(
        Badge,
        sample_badge
    )

    assert response.status_code == 400
    assert badge is not None
    assert badge.title == "Insignia de prueba"
    assert Badge.query.count() == 1


@pytest.mark.usefixtures("database")
def test_badge_escapes_xss_when_displaying_content(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que los datos de una insignia se almacenan
    sin modificar, pero se muestran escapados en HTML.
    """

    payload = "<script>alert(1)</script>"

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": payload,
            "issuer": "Coursera",
            "category": payload,
            "submit": "Guardar"
        }
    )

    badge = Badge.query.filter_by(
        title=payload
    ).first()

    assert response.status_code == 302
    assert badge is not None
    assert badge.title == payload
    assert badge.category == payload

    public_response = authenticated_client.get("/badges")
    admin_response = authenticated_client.get("/admin/badges")

    escaped_payload = (
        "&lt;script&gt;alert(1)&lt;/script&gt;"
    )

    for page_response in (
        public_response,
        admin_response
    ):
        html = page_response.get_data(as_text=True)

        assert page_response.status_code == 200
        assert escaped_payload in html
        assert payload not in html


# ============================================================
# ERRORES EN LAS OPERACIONES DE INSIGNIAS
# ============================================================

def test_create_badge_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al crear una insignia
    provoca una reversión de la transacción.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        "/admin/badges/new",
        data={
            "csrf_token": csrf_token,
            "title": "Insignia de prueba",
            "issuer": "Coursera",
            "platform": "Coursera",
            "category": "Programación",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


def test_edit_badge_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch,
    sample_badge: int
) -> None:
    """
    Comprueba que un error al editar una insignia
    provoca una reversión de la transacción.
    """

    url = f"/admin/badges/{sample_badge}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "Insignia modificada",
            "issuer": "IBM",
            "platform": "Coursera",
            "category": "Programación",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200

    database.session.expire_all()
    badge = database.session.get(Badge, sample_badge)

    assert badge is not None
    assert badge.title == "Insignia de prueba"
    assert badge.issuer == "Entidad de prueba"


def test_delete_badge_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch,
    sample_badge: int
) -> None:
    """
    Comprueba que un error al eliminar una insignia
    provoca una reversión de la transacción.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/badges/new"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/badges/{sample_badge}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()
    badge = database.session.get(Badge, sample_badge)

    assert badge is not None
    assert badge.title == "Insignia de prueba"
