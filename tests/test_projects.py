
"""
Pruebas de las rutas públicas y de administración de proyectos.
"""

import re

import pytest

from app.models import Project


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
def sample_project(database):
    """
    Crea un proyecto de ejemplo en la base de datos de pruebas.
    """

    project = Project(
        title="Proyecto de prueba",
        description="Descripción del proyecto de prueba.",
        technologies=["Python", "Flask"],
        github_url="https://github.com/example/project",
        demo_url="https://example.com",
        image="projects/example.png",
        category="Desarrollo web",
        featured=False
    )

    database.session.add(project)
    database.session.commit()

    return project.id


# ============================================================
# PORTFOLIO PÚBLICO
# ============================================================

def test_portfolio_displays_existing_projects(
    client,
    database
):
    """
    Comprueba que los proyectos guardados aparecen
    en la página pública del portfolio.
    """

    project = Project(
        title="Proyecto público",
        description="Descripción pública.",
        technologies=["Python"],
        featured=False
    )

    database.session.add(project)
    database.session.commit()

    response = client.get("/portfolio")

    assert response.status_code == 200
    assert b"Proyecto p" in response.data


def test_portfolio_displays_featured_projects_first(
    client,
    database
):
    """
    Comprueba que los proyectos destacados aparecen
    antes que los proyectos no destacados.
    """

    normal_project = Project(
        title="Proyecto normal",
        description="Proyecto sin destacar.",
        technologies=["Python"],
        featured=False
    )

    featured_project = Project(
        title="Proyecto destacado",
        description="Proyecto destacado.",
        technologies=["Flask"],
        featured=True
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
    client,
    route
):
    """
    Comprueba que las rutas administrativas de proyectos
    requieren iniciar sesión.
    """

    response = client.get(route)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_authenticated_admin_can_access_projects(
    authenticated_client
):
    """
    Comprueba que un administrador autenticado
    puede acceder al listado de proyectos.
    """

    response = authenticated_client.get("/admin/projects")

    assert response.status_code == 200


def test_authenticated_admin_can_access_new_project_form(
    authenticated_client
):
    """
    Comprueba que un administrador puede abrir
    el formulario de creación de proyectos.
    """

    response = authenticated_client.get(
        "/admin/projects/new"
    )

    assert response.status_code == 200


# ============================================================
# CREACIÓN DE PROYECTOS
# ============================================================

def test_create_project_saves_data_correctly(
    authenticated_client,
    database
):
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
            "image": "projects/new-project.png",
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
    assert project.image == "projects/new-project.png"
    assert project.category == "Desarrollo web"
    assert project.featured is True


def test_create_project_normalizes_optional_fields(
    authenticated_client,
    database
):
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
    authenticated_client,
    database,
    form_data
):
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


def test_create_project_rejects_invalid_urls(
    authenticated_client,
    database
):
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


# ============================================================
# EDICIÓN DE PROYECTOS
# ============================================================

def test_edit_project_updates_data_correctly(
    authenticated_client,
    database,
    sample_project
):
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
            "image": "projects/updated.png",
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
    assert project.image == "projects/updated.png"
    assert project.category == "Backend"
    assert project.featured is True


def test_edit_project_rejects_invalid_data(
    authenticated_client,
    database,
    sample_project
):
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
    authenticated_client,
    database,
    sample_project
):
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
    authenticated_client,
    route
):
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
