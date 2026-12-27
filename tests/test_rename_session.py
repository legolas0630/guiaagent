from fastapi.testclient import TestClient

from guiaagent.api import app


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    return TestClient(app)


def test_rename_session_keeps_draft_and_status(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        session = client.post(
            "/api/sessions", json={"input_text": "Build a landing page"}
        ).json()
        client.post(
            f"/api/sessions/{session['id']}/draft",
            json={"draft": {"subject": "Draft", "body": "Draft body"}},
        )

        response = client.patch(
            f"/api/sessions/{session['id']}", json={"title": "Client landing page"}
        )
        assert response.status_code == 200
        renamed = response.json()
        assert renamed["title"] == "Client landing page"
        assert renamed["draft"]["body"] == "Draft body"
        assert renamed["status"] == "ready"

        loaded = client.get(f"/api/sessions/{session['id']}").json()
        assert loaded["title"] == "Client landing page"


def test_rename_rejects_empty_title(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        session = client.post(
            "/api/sessions", json={"input_text": "Build a landing page"}
        ).json()
        response = client.patch(
            f"/api/sessions/{session['id']}", json={"title": "   "}
        )
        assert response.status_code == 400


def test_rename_missing_session_is_404(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        response = client.patch("/api/sessions/missing", json={"title": "New"})
        assert response.status_code == 404