from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _make_session(client):
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page con formulario y blog. "
            "Presupuesto de $40,000 MXN para la próxima semana.",
            "locale": "es",
        },
    )
    assert response.status_code == 200
    return response.json()


def _draft(body):
    return {"draft": {"subject": "Landing", "body": body, "next_steps": ["Publicar"]}}


def test_draft_revisions_capture_and_restore_previous(client):
    session = _make_session(client)
    assert client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v1")).status_code == 200
    after_first = client.get(f"/api/sessions/{session['id']}/revisions").json()
    assert after_first  # the workflow draft is kept as the first revision

    assert client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v5")).status_code == 200
    revisions = client.get(f"/api/sessions/{session['id']}/revisions").json()
    v1 = next(item for item in revisions if item["draft"]["body"] == "v1")

    restored = client.post(
        f"/api/sessions/{session['id']}/revisions/{v1['id']}/restore"
    )
    assert restored.status_code == 200
    assert restored.json()["draft"]["body"] == "v1"
    assert restored.json()["status"] == "ready"

    assert client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v6")).status_code == 200
    revisions = client.get(f"/api/sessions/{session['id']}/revisions").json()
    assert any(item["draft"]["body"] == "v1" for item in revisions)


def test_restore_missing_revision_is_404(client):
    session = _make_session(client)
    response = client.post(f"/api/sessions/{session['id']}/revisions/missing/restore")
    assert response.status_code == 404


def test_revision_diff_endpoint(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v1"))
    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v2"))
    revisions = client.get(f"/api/sessions/{session['id']}/revisions").json()
    v1 = next(item for item in revisions if item["draft"]["body"] == "v1")

    response = client.get(f"/api/sessions/{session['id']}/revisions/{v1['id']}/diff")
    assert response.status_code == 200
    data = response.json()
    assert data["before"]["body"] == "v1"
    assert data["after"]["body"] == "v2"
    assert "-" in data["diff"]
    assert "+" in data["diff"]


def test_revision_diff_missing_is_404(client):
    session = _make_session(client)
    response = client.get(f"/api/sessions/{session['id']}/revisions/missing/diff")
    assert response.status_code == 404


def test_export_json_includes_session_revisions_and_activity(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v2"))
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    client.post(
        f"/api/sessions/{session['id']}/quote-options/apply",
        json={"index": 1},
    )

    response = client.get(f"/api/sessions/{session['id']}/export.json")
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == 1
    assert payload["session"]["id"] == session["id"]
    assert "## Selected quote" in payload["session"]["draft"]["body"]
    assert payload["session"]["selected_quote"]["name"] == "Estándar"
    assert len(payload["draft_revisions"]) >= 1
    activity_types = {item["type"] for item in payload["session"]["activity"]}
    assert "draft" in activity_types
    assert "quote_options" in activity_types


def test_export_json_missing_session_is_404(client):
    assert client.get("/api/sessions/missing/export.json").status_code == 404