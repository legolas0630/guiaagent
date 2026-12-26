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


def test_activity_timeline_records_workflow_events(client):
    session = _make_session(client)
    client.post(
        f"/api/sessions/{session['id']}/draft",
        json={"draft": {"subject": "Landing", "body": "Borrador", "next_steps": ["Publicar"]}},
    )
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    client.post(
        f"/api/sessions/{session['id']}/changes",
        json={"note": "Faltan casos de uso"},
    )
    client.post(
        f"/api/sessions/{session['id']}/approve",
        json={"note": "Revisado con el cliente"},
    )

    loaded = client.get(f"/api/sessions/{session['id']}").json()
    types = [item["type"] for item in loaded["activity"]]
    assert "created" in types
    assert "draft" in types
    assert "quote_options" in types
    assert "changes_requested" in types
    assert "approved" in types

    by_type = {item["type"]: item for item in loaded["activity"]}
    assert by_type["changes_requested"]["note"] == "Faltan casos de uso"
    assert by_type["approved"]["note"] == "Revisado con el cliente"
    assert all(item.get("at") for item in loaded["activity"] if item["type"] != "created")