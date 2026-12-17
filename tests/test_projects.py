"""
Pruebas de las rutas públicas y de administración de proyectos.
"""

import re
from types import SimpleNamespace

import pytest
from flask.testing import FlaskClient
from flask_sqlalchemy import SQLAlchemy

from app.forms.project import validate_project_image
from app.models import Project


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
def sample_project(database: SQLAlchemy) -> int:
    """
    Crea un proyecto de ejemplo en la base de datos de pruebas.
    """

    project = Project(
        title="Proyecto de prueba", # pyright: ignore[reportCallIssue]
        description="Descripción del proyecto de prueba.", # pyright: ignore[reportCallIssue]
        technologies=["Python", "Flask"], # pyright: ignore[reportCallIssue]
        github_url="https://github.com/example/project", # pyright: ignore[reportCallIssue]
        demo_url="https://example.com", # pyright: ignore[reportCallIssue]
        image="img/projects/example.png", # pyright: ignore[reportCallIssue]
        category="Desarrollo web", # pyright: ignore[reportCallIssue]
        featured=False # pyright: ignore[reportCallIssue]
    )

    database.session.add(project)
    database.session.commit()

    return project.id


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
# PORTFOLIO PÚBLICO
# ============================================================

def test_portfolio_displays_existing_projects(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que los proyectos guardados aparecen
    en la página pública del portfolio.
    """

    project = Project(
        title="Proyecto público", # pyright: ignore[reportCallIssue]
        description="Descripción pública.", # pyright: ignore[reportCallIssue]
        technologies=["Python"], # pyright: ignore[reportCallIssue]
        featured=False # pyright: ignore[reportCallIssue]
    )

    database.session.add(project)
    database.session.commit()

    response = client.get("/portfolio")

    assert response.status_code == 200
    assert b"Proyecto p" in response.data


def test_portfolio_displays_featured_projects_first(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que los proyectos destacados aparecen
    antes que los proyectos no destacados.
    """

    normal_project = Project(
        title="Proyecto normal", # pyright: ignore[reportCallIssue]
        description="Proyecto sin destacar.", # pyright: ignore[reportCallIssue]
        technologies=["Python"], # pyright: ignore[reportCallIssue]
        featured=False # pyright: ignore[reportCallIssue]
    )

    featured_project = Project(
        title="Proyecto destacado", # pyright: ignore[reportCallIssue]
        description="Proyecto destacado.", # pyright: ignore[reportCallIssue]
        technologies=["Flask"], # pyright: ignore[reportCallIssue]
        featured=True # pyright: ignore[reportCallIssue]
    )

    database.session.add_all([
        normal_project,
        featured_project
    ])

    database.session.commit()

    response = client.get("/portfolio")

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Proyecto destacado") < html.index(
        "Proyecto normal"
    )


def test_projects_displays_local_project_image(
    client: FlaskClient,
    database: SQLAlchemy
) -> None:
    """
    Comprueba que las imágenes locales de los proyectos
    se muestran correctamente en la página pública.
    """

    project = Project(
        title="Proyecto con imagen local", # pyright: ignore[reportCallIssue]
        description="Descripción de prueba", # pyright: ignore[reportCallIssue]
        image="img/projects/proyecto.png" # pyright: ignore[reportCallIssue]
    )

    database.session.add(project)
    database.session.commit()

    response = client.get("/portfolio")

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert (
        '/static/img/projects/proyecto.png'
        in html
    )


# ============================================================
# ACCESO Y PERMISOS
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/projects",
        "/admin/projects/new"
    ]
)
def test_project_admin_routes_require_authentication(
    client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que las rutas administrativas de proyectos
    requieren iniciar sesión.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_projects(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador autenticado
    puede acceder al listado de proyectos.
    """

    response = authenticated_client.get("/admin/projects")

    assert response.status_code == 200


def test_authenticated_admin_can_access_new_project_form(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que un administrador puede abrir
    el formulario de creación de proyectos.
    """

    response = authenticated_client.get(
        "/admin/projects/new"
    )

    assert response.status_code == 200


# ============================================================
# REPRESENTACIÓN DE PROJECTOS
# ============================================================

def test_project_repr() -> None:
    """Comprueba la representación textual de Project."""

    project = Project(title="Portfolio") # pyright: ignore[reportCallIssue]

    assert repr(project) == "<Project Portfolio>"


# ============================================================
# CREACIÓN DE PROYECTOS
# ============================================================

@pytest.mark.usefixtures("database")
def test_create_project_saves_data_correctly(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que se puede crear un proyecto y que sus datos
    se almacenan correctamente en la base de datos.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": "Nuevo proyecto",
            "description": "Descripción del nuevo proyecto.",
            "technologies": "Python, Flask, SQLAlchemy",
            "github_url": "https://github.com/example/new-project",
            "demo_url": "https://example.com",
            "image": "img/projects/new-project.png",
            "category": "Desarrollo web",
            "featured": "y",
            "submit": "Guardar"
        }
    )

    project = Project.query.filter_by(
        title="Nuevo proyecto"
    ).first()

    assert response.status_code == 302
    assert project is not None
    assert project.description == "Descripción del nuevo proyecto."
    assert project.technologies == [
        "Python",
        "Flask",
        "SQLAlchemy"
    ]
    assert project.github_url == (
        "https://github.com/example/new-project"
    )
    assert project.demo_url == "https://example.com"
    assert project.image == "img/projects/new-project.png"
    assert project.category == "Desarrollo web"
    assert project.featured is True


@pytest.mark.usefixtures("database")
def test_create_project_normalizes_optional_fields(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que los espacios y campos opcionales vacíos
    se procesan correctamente al crear un proyecto.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": " Proyecto con espacios ",
            "description": " Descripción de prueba ",
            "technologies": " Python, Flask, , SQLAlchemy ",
            "github_url": "",
            "demo_url": "",
            "image": "",
            "category": "",
            "submit": "Guardar"
        }
    )

    project = Project.query.filter_by(
        title="Proyecto con espacios"
    ).first()

    assert response.status_code == 302
    assert project is not None
    assert project.description == "Descripción de prueba"
    assert project.technologies == [
        "Python",
        "Flask",
        "SQLAlchemy"
    ]
    assert project.github_url is None
    assert project.demo_url is None
    assert project.image is None
    assert project.category is None
    assert project.featured is False


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    "form_data",
    [
        {
            "title": "",
            "description": "Descripción válida"
        },
        {
            "title": "Proyecto válido",
            "description": ""
        },
        {
            "title": "A" * 151,
            "description": "Descripción válida"
        }
    ]
)
def test_create_project_rejects_invalid_required_fields(
    authenticated_client: FlaskClient,
    form_data: dict[str, str]
) -> None:
    """
    Comprueba que el formulario rechaza títulos vacíos,
    descripciones vacías y títulos demasiado largos.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            **form_data,
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Project.query.count() == 0


@pytest.mark.usefixtures("database")
def test_create_project_rejects_invalid_urls(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que el formulario rechaza una URL incorrecta.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto con URL incorrecta",
            "description": "Descripción de prueba.",
            "technologies": "Python",
            "github_url": "esto-no-es-una-url",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Project.query.count() == 0


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        # Título.
        ("title", "Proyecto\nmalicioso"),
        ("title", "Proyecto\r\nmalicioso"),
        ("title", "Proyecto\tde prueba"),

        # Tecnologías.
        ("technologies", "Python\nFlask"),
        ("technologies", "Python\r\nFlask"),
        ("technologies", "Python\tFlask"),

        # URL de GitHub.
        ("github_url", "https://github\n.com/example/project"),
        ("github_url", "https://github.com/example\r\n/project"),

        # URL de demostración.
        ("demo_url", "https://\nexample.com"),
        ("demo_url", "https://example.\r\ncom"),

        # Imagen.
        ("image", "img/projects/\nexample.png"),
        ("image", "img/\r\nprojects/example.png"),

        # Categoría.
        ("category", "Desarrollo web\nmalicioso"),
        ("category", "Desarrollo web\r\nmalicioso"),
        ("category", "Desarrollo\tweb")
    ]
)
def test_project_rejects_control_characters(
    authenticated_client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que se rechazan caracteres de control
    en los campos de texto del formulario de proyectos.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    data = {
        "title": "Proyecto de prueba",
        "description": "Descripción del proyecto de prueba.",
        "technologies": "Python, Flask",
        "github_url": "https://github.com/example/project",
        "demo_url": "https://example.com",
        "image": "img/projects/example.png",
        "category": "Desarrollo web",
        "csrf_token": csrf_token,
        "submit": "Guardar proyecto"
    }

    data[field] = value

    response = authenticated_client.post(
        "/admin/projects/new",
        data=data
    )

    assert response.status_code == 200
    assert Project.query.count() == 0
    assert b"El campo contiene caracteres no permitidos." in response.data


# ============================================================
# EDICIÓN DE PROYECTOS
# ============================================================

def test_edit_project_updates_data_correctly(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_project: int
) -> None:
    """
    Comprueba que un administrador puede modificar
    correctamente un proyecto existente.
    """

    url = f"/admin/projects/{sample_project}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto modificado",
            "description": "Nueva descripción.",
            "technologies": "Python, Django, PostgreSQL",
            "github_url": "https://github.com/example/updated",
            "demo_url": "https://updated.example.com",
            "image": "img/projects/updated.png",
            "category": "Backend",
            "featured": "y",
            "submit": "Guardar"
        }
    )

    project = database.session.get(
        Project,
        sample_project
    )

    assert response.status_code == 302
    assert project is not None
    assert project.title == "Proyecto modificado"
    assert project.description == "Nueva descripción."
    assert project.technologies == [
        "Python",
        "Django",
        "PostgreSQL"
    ]
    assert project.github_url == (
        "https://github.com/example/updated"
    )
    assert project.demo_url == "https://updated.example.com"
    assert project.image == "img/projects/updated.png"
    assert project.category == "Backend"
    assert project.featured is True


def test_edit_project_rejects_invalid_data(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_project: int
) -> None:
    """
    Comprueba que un formulario de edición inválido
    no modifica los datos existentes.
    """

    url = f"/admin/projects/{sample_project}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto modificado",
            "description": "Descripción nueva.",
            "github_url": "URL incorrecta",
            "submit": "Guardar"
        }
    )

    project = database.session.get(
        Project,
        sample_project
    )

    assert response.status_code == 200
    assert project is not None
    assert project.title == "Proyecto de prueba"
    assert project.description == (
        "Descripción del proyecto de prueba."
    )


# ============================================================
# ELIMINACIÓN DE PROYECTOS
# ============================================================

def test_delete_project(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_project: int
) -> None:
    """
    Comprueba que un administrador puede eliminar
    un proyecto mediante una petición POST.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        f"/admin/projects/{sample_project}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    project = database.session.get(
        Project,
        sample_project
    )

    assert response.status_code == 302
    assert project is None


# ============================================================
# RECURSOS INEXISTENTES
# ============================================================

@pytest.mark.parametrize(
    "route",
    [
        "/admin/projects/999999/edit",
        "/admin/projects/999999/delete"
    ]
)
def test_nonexistent_project_returns_404(
    authenticated_client: FlaskClient,
    route: str
) -> None:
    """
    Comprueba que se obtiene un error 404 al intentar
    acceder a un proyecto que no existe.
    """

    if route.endswith("/delete"):
        csrf_token = get_csrf_token(
            authenticated_client,
            "/admin/projects/new"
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

def test_validate_project_image_accepts_relative_path() -> None:
    """
    Comprueba que se aceptan rutas relativas válidas
    para las imágenes de proyectos.
    """

    field = SimpleNamespace(data="img/projects/proyecto.png")

    validate_project_image(None, field)


def test_validate_project_image_accepts_empty_value() -> None:
    """
    Comprueba que se permite dejar vacío el campo
    de imagen del proyecto.
    """

    field = SimpleNamespace(data="")

    validate_project_image(None, field)


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("github_url", "javascript:alert(1)"),
        ("github_url", "data:text/html,test"),
        ("demo_url", "javascript:alert(1)"),
        ("demo_url", "data:text/html,test")
    ]
)
def test_create_project_rejects_dangerous_url_schemes(
    authenticated_client: FlaskClient,
    field: str,
    value: str
) -> None:
    """
    Comprueba que las URL de proyectos solo admiten
    los protocolos HTTP y HTTPS.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto con URL peligrosa",
            "description": "Descripción de prueba.",
            field: value,
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Project.query.count() == 0


@pytest.mark.usefixtures("database")
@pytest.mark.parametrize(
    "image_path",
    [
        "https://example.com/image.png",
        "http://example.com/image.png",
        "/img/projects/image.png",
        "../../config.py",
        "img/projects/../../config.py",
        r"img/projects\image.png",
        "img/projects/image.exe",
        "img/other/image.png",
        "projects/image.png"
    ]
)
def test_create_project_rejects_invalid_image_paths(
    authenticated_client: FlaskClient,
    image_path: str
) -> None:
    """
    Comprueba que las imágenes de proyectos deben utilizar
    rutas relativas válidas dentro de img/projects/.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto con imagen incorrecta",
            "description": "Descripción de prueba.",
            "image": image_path,
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Project.query.count() == 0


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
def test_project_mutations_reject_invalid_csrf(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    sample_project: int,
    operation: str,
    csrf_token: str | None
) -> None:
    """
    Comprueba que crear, editar y eliminar proyectos
    rechaza las peticiones sin un token CSRF válido.
    """

    if operation == "create":
        url = "/admin/projects/new"
        data = {
            "title": "Proyecto no autorizado",
            "description": "No debería guardarse."
        }

    elif operation == "edit":
        url = f"/admin/projects/{sample_project}/edit"
        data = {
            "title": "Proyecto modificado",
            "description": "No debería modificarse."
        }

    else:
        url = f"/admin/projects/{sample_project}/delete"
        data = {}

    if csrf_token is not None:
        data["csrf_token"] = csrf_token

    response = authenticated_client.post(
        url,
        data=data
    )

    project = database.session.get(
        Project,
        sample_project
    )

    assert response.status_code == 400
    assert project is not None
    assert project.title == "Proyecto de prueba"
    assert Project.query.count() == 1


@pytest.mark.usefixtures("database")
def test_project_escapes_xss_when_displaying_content(authenticated_client: FlaskClient) -> None:
    """
    Comprueba que los datos de un proyecto se almacenan
    sin modificar, pero se muestran escapados en HTML.
    """

    payload = "<script>alert(1)</script>"

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": payload,
            "description": payload,
            "submit": "Guardar"
        }
    )

    project = Project.query.filter_by(
        title=payload
    ).first()

    assert response.status_code == 302
    assert project is not None
    assert project.title == payload
    assert project.description == payload

    public_response = authenticated_client.get("/portfolio")
    admin_response = authenticated_client.get("/admin/projects")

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
# ERRORES EN LAS OPERACIONES DE PROYECTOS
# ============================================================

def test_create_project_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    Comprueba que un error al crear un proyecto
    provoca una reversión de la transacción.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        "/admin/projects/new",
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto de prueba",
            "description": "Descripción del proyecto.",
            "technologies": "Python, Flask",
            "image": "img/projects/example.png",
            "category": "Web",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200
    assert Project.query.count() == 0


def test_edit_project_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch,
    sample_project: int
) -> None:
    """
    Comprueba que un error al editar un proyecto
    provoca una reversión de la transacción.
    """

    url = f"/admin/projects/{sample_project}/edit"

    csrf_token = get_csrf_token(
        authenticated_client,
        url
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        url,
        data={
            "csrf_token": csrf_token,
            "title": "Proyecto modificado",
            "description": "Descripción modificada.",
            "technologies": "Python, Flask",
            "image": "img/projects/example.png",
            "category": "Web",
            "submit": "Guardar"
        }
    )

    assert response.status_code == 200

    database.session.expire_all()
    project = database.session.get(Project, sample_project)

    assert project is not None
    assert project.title == "Proyecto de prueba"
    assert project.description == "Descripción del proyecto de prueba."


def test_delete_project_handles_database_error(
    authenticated_client: FlaskClient,
    database: SQLAlchemy,
    monkeypatch: pytest.MonkeyPatch,
    sample_project: int
) -> None:
    """
    Comprueba que un error al eliminar un proyecto
    provoca una reversión de la transacción.
    """

    csrf_token = get_csrf_token(
        authenticated_client,
        "/admin/projects/new"
    )

    force_commit_failure(monkeypatch, database)

    response = authenticated_client.post(
        f"/admin/projects/{sample_project}/delete",
        data={
            "csrf_token": csrf_token
        }
    )

    assert response.status_code == 302

    database.session.expire_all()
    project = database.session.get(Project, sample_project)

    assert project is not None
    assert project.title == "Proyecto de prueba"
