from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_mock_session_draft_approve_export(client):
    response = client.post(
        "/api/sessions",
        json={
            "input_text": (
                "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
                "Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN."
            ),
            "locale": "es",
        },
    )
    assert response.status_code == 200
    session = response.json()
    assert session["status"] == "ready"
    assert session["extraction"]["project"]
    assert session["draft"]["body"]
    assert session["draft"]["next_steps"]

    approved = client.post(
        f"/api/sessions/{session['id']}/approve",
        json={"draft": {**session["draft"], "body": session["draft"]["body"] + "\n"}},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    exported = client.post(f"/api/sessions/{session['id']}/export")
    assert exported.status_code == 200
    payload = exported.json()
    assert payload["filename"].endswith(".md")
    assert "GuiaAgent" in payload["content"]


def test_settings_requires_key_when_live(client):
    response = client.put(
        "/api/settings",
        json={
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "mock": False,
            "locale": "es",
            "api_key": None,
        },
    )
    assert response.status_code == 400


def test_settings_demo_mode(client):
    response = client.put(
        "/api/settings",
        json={
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "mock": True,
            "locale": "en",
            "api_key": None,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mock"] is True
    assert data["locale"] == "en"
    assert data["has_api_key"] is False