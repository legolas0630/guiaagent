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
            "input_text": (
                "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
                "Quiero publicarla para la semana del 15 de diciembre. "
                "Presupuesto aproximado de $40,000 MXN."
            ),
            "locale": "es",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_followup_includes_note_and_project(client):
    session = _make_session(client)
    response = client.post(
        f"/api/sessions/{session['id']}/followup",
        json={"note": "Pasar a la llamada del viernes."},
    )
    assert response.status_code == 200
    followup = response.json()["followup"]
    assert "Pasar a la llamada del viernes" in followup["body"]
    assert "landing page" in followup["body"].lower()
    assert followup["quote"] == session["draft"]["quote"]


def test_followup_can_be_saved_and_reloaded(client):
    session = _make_session(client)
    created = client.post(
        f"/api/sessions/{session['id']}/followup",
        json={"note": "Seguimiento inicial."},
    )
    assert created.status_code == 200
    followup = created.json()["followup"]

    updated_body = followup["body"] + "\n\nCierre agregado."
    saved = client.put(
        f"/api/sessions/{session['id']}/followup",
        json={"draft": {**followup, "body": updated_body}},
    )
    assert saved.status_code == 200
    assert saved.json()["followup"]["body"] == updated_body

    loaded = client.get(f"/api/sessions/{session['id']}").json()
    assert loaded["followup"]["body"] == updated_body


def test_followup_missing_session_is_404(client):
    assert client.post("/api/sessions/missing/followup", json={}).status_code == 404
    assert client.put("/api/sessions/missing/followup", json={"draft": {}}).status_code == 404