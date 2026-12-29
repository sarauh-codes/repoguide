import pytest

from repoguide.web import create_app


@pytest.fixture
def client():
    # Flask's test client calls routes directly, without starting a server.
    return create_app().test_client()


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"RepoGuide" in response.data


def test_status_route(client):
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/static/css/style.css", "/static/js/app.js"])
def test_static_files_are_served(client, path):
    response = client.get(path)
    assert response.status_code == 200
    response.close()
