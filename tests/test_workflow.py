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


def test_agents_are_seeded_and_can_be_selected(client):
    agents = client.get("/api/agents").json()
    slugs = {agent["slug"] for agent in agents}
    assert "orchestrator" in slugs
    assert "implementation-engineer" in slugs
    assert "aztli" in slugs

    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page para mi estudio.",
            "locale": "es",
            "agent_id": next(agent["id"] for agent in agents if agent["slug"] == "orchestrator"),
        },
    )
    assert response.status_code == 200
    assert response.json()["agent_id"]


def test_custom_agent_can_be_created(client):
    created = client.post(
        "/api/agents",
        json={
            "name": "Test Editor",
            "description": "Edits copy.",
            "system_prompt": "You are a concise editor.",
            "tools": ["guia_read_file"],
        },
    )
    assert created.status_code == 200
    agent = created.json()
    assert agent["slug"] == "test-editor"
    assert any(item["id"] == agent["id"] for item in client.get("/api/agents").json())


def test_lite_mode_blocks_agent_management(client):
    saved = client.put(
        "/api/settings",
        json={
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "mock": True,
            "locale": "es",
            "mode": "lite",
            "api_key": None,
        },
    )
    assert saved.status_code == 200
    assert saved.json()["mode"] == "lite"
    assert client.get("/api/agents").status_code == 403


def test_mcp_server_crud(client):
    created = client.post(
        "/api/mcp/servers",
        json={"name": "Fake", "command": "python", "args": ["-m", "nothing"]},
    )
    assert created.status_code == 200
    server = created.json()
    assert server["id"]
    assert any(item["id"] == server["id"] for item in client.get("/api/mcp/servers").json())
    assert client.delete(f"/api/mcp/servers/{server['id']}").status_code == 200


def test_agent_run_endpoint_is_wired(client):
    agent = next(
        item
        for item in client.get("/api/agents").json()
        if item["slug"] == "orchestrator"
    )
    response = client.post(
        f"/api/agents/{agent['id']}/run",
        json={
            "message": "Smoke test",
            "workspace_root": ".",
            "allow_writes": False,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["transcript"]
    assert data["status"] in {"completed", "max_steps", "error"}
    assert client.get(f"/api/agents/{agent['id']}/runs").json()