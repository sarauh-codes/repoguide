from pathlib import Path

import pytest

from repoguide.scanner import scan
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


def test_scan_lists_files_and_skipped_items(client, tmp_path):
    (tmp_path / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (tmp_path / ".env").write_text("TOKEN=fake-value\n", encoding="utf-8")

    response = client.post("/api/scan", json={"path": str(tmp_path)})

    assert response.status_code == 200
    assert response.get_json() == {
        "files": ["app.py"],
        "skipped": [{"path": ".env", "reason": "possible secret"}],
        # Line ranges only: the file text is not sent to the page.
        "chunks": [{"path": "app.py", "start_line": 1, "end_line": 1}],
    }
    assert b"fake-value" not in response.data


@pytest.mark.parametrize("body", [{}, {"path": ""}, {"path": 5}, {"path": "relative"}, ["x"]])
def test_scan_rejects_bad_input_with_a_message(client, body):
    response = client.post("/api/scan", json=body)

    assert response.status_code == 400
    assert response.get_json()["error"]


def test_scan_only_accepts_json(client, tmp_path):
    # Other websites can send plain form posts to localhost, but not JSON.
    response = client.post("/api/scan", data={"path": str(tmp_path)})

    assert response.status_code == 400


def test_requests_for_other_host_names_are_refused(client, tmp_path):
    response = client.post(
        "/api/scan", json={"path": str(tmp_path)}, headers={"Host": "evil.example"}
    )

    assert response.status_code == 400


def test_home_page_has_a_scan_form(client):
    page = client.get("/").data
    assert b'id="scan-form"' in page
    assert b'id="folder"' in page


def test_sample_repo_scans_cleanly():
    result = scan(Path(__file__).resolve().parent.parent / "sample_repo")

    assert result.files == [
        "README.md", "app/auth.py", "app/emailer.py", "app/main.py", "app/pricing.py",
        "app/storage.py", "app/tasks.py", "tests/test_auth.py",
    ]
