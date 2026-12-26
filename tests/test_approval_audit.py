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


def test_approval_note_and_timestamp(client):
    session = _make_session(client)
    response = client.post(
        f"/api/sessions/{session['id']}/approve",
        json={"note": "Revisado con el cliente"},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "approved"
    assert updated["approval_note"] == "Revisado con el cliente"
    assert updated["approved_at"]


def test_approval_without_note(client):
    session = _make_session(client)
    response = client.post(f"/api/sessions/{session['id']}/approve", json={})
    assert response.status_code == 200
    assert response.json()["approval_note"] == ""
    assert response.json()["approved_at"]


def test_export_includes_approval_metadata(client):
    session = _make_session(client)
    client.post(
        f"/api/sessions/{session['id']}/approve",
        json={"note": "Revisado con el cliente"},
    )
    response = client.post(f"/api/sessions/{session['id']}/export")
    assert response.status_code == 200
    content = response.json()["content"]
    assert "## Aprobación" in content
    assert "Fecha:" in content
    assert "Nota: Revisado con el cliente" in content


def test_approve_missing_session_is_404(client):
    assert client.post("/api/sessions/missing/approve", json={}).status_code == 404


def test_request_changes_updates_status_and_export(client):
    session = _make_session(client)
    response = client.post(
        f"/api/sessions/{session['id']}/changes",
        json={"note": "Faltan dos casos de uso"},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "changes_requested"
    assert updated["changes_note"] == "Faltan dos casos de uso"
    assert updated["changes_requested_at"]

    exported = client.post(f"/api/sessions/{session['id']}/export")
    assert exported.status_code == 200
    content = exported.json()["content"]
    assert "## Cambios solicitados" in content
    assert "Fecha:" in content
    assert "Nota: Faltan dos casos de uso" in content


def test_request_changes_missing_session_is_404(client):
    assert client.post("/api/sessions/missing/changes", json={}).status_code == 404