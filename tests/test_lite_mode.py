from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app

SAMPLE = (
    "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
    "Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN."
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _set_mode(client, mode):
    response = client.put(
        "/api/settings",
        json={
            "base_url": "https://example.invalid/v1",
            "model": "gpt-4o-mini",
            "mock": True,
            "locale": "es",
            "mode": mode,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_lite_mode_hides_agents_and_mcp(client):
    _set_mode(client, "lite")

    assert client.get("/api/agents").status_code == 403
    assert client.get("/api/mcp/servers").status_code == 403
    assert client.post("/api/agents", json={"name": "Custom agent"}).status_code == 403
    assert client.post("/api/agents/import", json={"payload": {"name": "Custom agent"}}).status_code == 403
    assert client.post("/api/mcp/servers", json={"name": "local", "command": "echo"}).status_code == 403


def test_lite_mode_keeps_templates_memories_and_draft_loop(client):
    _set_mode(client, "lite")

    assert client.get("/api/templates").status_code == 200
    assert client.get("/api/memories").status_code == 200

    created = client.post("/api/sessions", json={"input_text": SAMPLE, "locale": "es"})
    assert created.status_code == 200
    session = created.json()
    session_id = session["id"]

    saved = client.post(
        f"/api/sessions/{session_id}/draft",
        json={"draft": {**session["draft"], "body": "Borrador editado desde Lite."}},
    )
    assert saved.status_code == 200

    approved = client.post(f"/api/sessions/{session_id}/approve", json={})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    exported = client.post(f"/api/sessions/{session_id}/export")
    assert exported.status_code == 200
    assert "Borrador editado desde Lite." in exported.json()["content"]


def test_lite_page_is_served_without_agent_ui(client):
    page = client.get("/lite.html")
    assert page.status_code == 200
    assert "GuiaAgent Lite" in page.text
    assert 'data-lite="true"' in page.text
    assert 'id="agentSelect"' not in page.text
    assert 'id="liteNote"' in page.text


def test_switching_back_to_full_restores_agents(client):
    _set_mode(client, "lite")
    assert client.get("/api/agents").status_code == 403

    _set_mode(client, "full")
    assert client.get("/api/agents").status_code == 200
    assert client.get("/api/mcp/servers").status_code == 200