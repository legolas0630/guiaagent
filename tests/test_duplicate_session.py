from fastapi.testclient import TestClient

from guiaagent.api import app


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    return TestClient(app)


def _draft(body):
    return {
        "draft": {
            "subject": "Draft",
            "body": body,
            "next_steps": ["Confirm scope"],
        }
    }


def test_duplicate_session_copies_draft_and_revisions(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        source = client.post(
            "/api/sessions", json={"input_text": "Build a landing page"}
        ).json()
        client.post(
            f"/api/sessions/{source['id']}/draft", json=_draft("first draft")
        )
        client.post(
            f"/api/sessions/{source['id']}/draft", json=_draft("second draft")
        )

        response = client.post(f"/api/sessions/{source['id']}/duplicate")
        assert response.status_code == 200
        duplicated = response.json()
        assert duplicated["session"]["id"] != source["id"]
        assert duplicated["session"]["title"] == f"Copy of {source['title']}"
        assert duplicated["session"]["status"] == "ready"
        assert duplicated["session"]["draft"]["body"] == "second draft"
        assert duplicated["revision_count"] >= 1

        revisions = client.get(
            f"/api/sessions/{duplicated['session']['id']}/revisions"
        ).json()
        bodies = {revision["draft"]["body"] for revision in revisions}
        assert "first draft" in bodies
        assert duplicated["session"]["draft"]["body"] == "second draft"


def test_duplicate_missing_session_is_404(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        response = client.post("/api/sessions/missing/duplicate")
        assert response.status_code == 404