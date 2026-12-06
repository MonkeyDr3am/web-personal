
"""
Pruebas de las rutas públicas y de administración de insignias.
"""

import re
from datetime import date

import pytest

from app.models import Badge


def get_csrf_token(client, url):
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
def sample_badge(database):
    """
    Crea una insignia de ejemplo en la base de datos de pruebas.
    """

    badge = Badge(
        title="Insignia de prueba",
        issuer="Entidad de prueba",
        platform="Coursera",
        badge_url="https://example.com/badge",
        image_url="https://example.com/badge.png",
        category="Programación",
        issued_at=date(2026, 1, 15)
    )

    database.session.add(badge)
    database.session.commit()

    return badge.id


def force_commit_failure(monkeypatch, database):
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
    client,
    database
):
    """
    Comprueba que las insignias guardadas aparecen
    en la página pública de insignias.
    """

    badge = Badge(
        title="Insignia pública",
        issuer="Coursera",
        platform="Coursera",
        category="Programación",
        issued_at=date(2026, 1, 15)
    )

    database.session.add(badge)
    database.session.commit()

    response = client.get("/badges")

    assert response.status_code == 200
    assert b"Insignia p" in response.data


def test_badges_displays_newest_issued_first(
    client,
    database
):
    """
    Comprueba que las insignias se ordenan por fecha
    de expedición, mostrando primero las más recientes.
    """

    old_badge = Badge(
        title="Insignia antigua",
        issuer="Coursera",
        issued_at=date(2024, 1, 10)
    )

    new_badge = Badge(
        title="Insignia reciente",
        issuer="Coursera",
        issued_at=date(2026, 5, 20)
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
    client,
    route
):
    """
    Comprueba que las rutas administrativas de insignias
    requieren iniciar sesión.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_badges(
    authenticated_client
):
    """
    Comprueba que un administrador autenticado
    puede acceder al listado de insignias.
    """

    response = authenticated_client.get("/admin/badges")

    assert response.status_code == 200


def test_authenticated_admin_can_access_new_badge_form(
    authenticated_client
):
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

def test_badge_repr():
    badge = Badge(title="Python")
    assert repr(badge) == "<Badge Python>"


# ============================================================
# CREACIÓN DE INSIGNIAS
# ============================================================

def test_create_badge_saves_data_correctly(
    authenticated_client,
    database
):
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
            "image_url": "https://example.com/new-badge.png",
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
    assert badge.image_url == "https://example.com/new-badge.png"
    assert badge.category == "Desarrollo web"
    assert badge.issued_at == date(2026, 3, 15)


def test_create_badge_normalizes_optional_fields(
    authenticated_client,
    database
):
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
            "image_url": "",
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
    assert badge.image_url is None
    assert badge.category is None
    assert badge.issued_at is None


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
    authenticated_client,
    database,
    form_data
):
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


@pytest.mark.parametrize(
    "field",
    [
        "badge_url",
        "image_url"
    ]
)
def test_create_badge_rejects_invalid_urls(
    authenticated_client,
    database,
    field
):
    """
    Comprueba que el formulario rechaza URL incorrectas
    tanto para la insignia como para su imagen.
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
            field: "esto-no-es-una-url",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Badge.query.count() == 0


def test_create_badge_rejects_invalid_date(
    authenticated_client,
    database
):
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


# ============================================================
# EDICIÓN DE INSIGNIAS
# ============================================================

def test_edit_badge_updates_data_correctly(
    authenticated_client,
    database,
    sample_badge
):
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
            "image_url": "https://example.com/updated.png",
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
    assert badge.image_url == "https://example.com/updated.png"
    assert badge.category == "Inteligencia artificial"
    assert badge.issued_at == date(2026, 6, 10)


def test_edit_badge_rejects_invalid_data(
    authenticated_client,
    database,
    sample_badge
):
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
    authenticated_client,
    database,
    sample_badge
):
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
    authenticated_client,
    route
):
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

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("badge_url", "javascript:alert(1)"),
        ("badge_url", "data:text/html,test"),
        ("image_url", "javascript:alert(1)"),
        ("image_url", "data:text/html,test")
    ]
)
def test_create_badge_rejects_dangerous_url_schemes(
    authenticated_client,
    database,
    field,
    value
):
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
    authenticated_client,
    database,
    sample_badge,
    operation,
    csrf_token
):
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


def test_badge_escapes_xss_when_displaying_content(
    authenticated_client,
    database
):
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
    authenticated_client,
    database,
    monkeypatch
):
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
    authenticated_client,
    database,
    monkeypatch,
    sample_badge
):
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
    authenticated_client,
    database,
    monkeypatch,
    sample_badge
):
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
