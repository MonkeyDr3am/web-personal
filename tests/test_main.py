
"""
Pruebas de las rutas públicas principales.
"""

import pytest


@pytest.mark.parametrize(
    "route",
    [
        "/",
        "/portfolio",
        "/badges",
        "/about",
        "/contact"
    ]
)
def test_public_pages_return_200(client, route):
    """
    Comprueba que todas las páginas públicas
    responden correctamente mediante GET.
    """

    response = client.get(route)

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")


def test_portfolio_page_without_projects(client):
    """
    Comprueba que el portfolio se muestra correctamente
    cuando todavía no existen proyectos publicados.
    """

    response = client.get("/portfolio")

    assert response.status_code == 200


def test_badges_page_without_badges(client):
    """
    Comprueba que la página de insignias se muestra
    correctamente cuando no existen insignias publicadas.
    """

    response = client.get("/badges")

    assert response.status_code == 200
