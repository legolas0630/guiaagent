from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _session_payload(**overrides):
    payload = {
        "input_text": (
            "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
            "Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN."
        ),
        "locale": "es",
    }
    payload.update(overrides)
    return payload


def test_templates_are_listed(client):
    templates = client.get("/api/templates").json()
    ids = {template["id"] for template in templates}
    assert {"landing-page", "automation", "brand-site", "app", "research", "content"} <= ids


def test_session_uses_template_in_draft(client):
    response = client.post(
        "/api/sessions",
        json=_session_payload(template_id="landing-page"),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["extraction"]["template"]["id"] == "landing-page"
    assert data["extraction"]["template"]["name"] == "Landing page"
    assert data["draft"]["template"]["id"] == "landing-page"
    assert "Enfoque: Landing page." in data["draft"]["body"]


def test_invalid_template_is_rejected(client):
    response = client.post("/api/sessions", json=_session_payload(template_id="missing"))
    assert response.status_code == 400
    assert "Template not found" in response.json()["detail"]


def test_memory_crud_and_context(client):
    saved = client.put(
        "/api/memories",
        json={"key": "tone", "value": "cercano y directo"},
    )
    assert saved.status_code == 200
    assert {"key": "tone", "value": "cercano y directo"} in saved.json()

    response = client.post("/api/sessions", json=_session_payload())
    assert response.status_code == 200
    assert "Notas de contexto: tone: cercano y directo." in response.json()["draft"]["body"]

    assert client.delete("/api/memories/tone").status_code == 200
    assert client.get("/api/memories").json() == []
    assert client.delete("/api/memories/tone").status_code == 404


def test_memory_requires_a_key(client):
    response = client.put("/api/memories", json={"key": "  ", "value": "x"})
    assert response.status_code == 400