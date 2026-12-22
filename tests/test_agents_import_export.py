import pytest
from fastapi.testclient import TestClient

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _agent(**overrides):
    payload = {
        "name": "Import Editor",
        "description": "Edits copy.",
        "system_prompt": "You are a concise copy editor.",
        "tools": ["guia_read_file"],
        "mcp_servers": [],
    }
    payload.update(overrides)
    return payload


def test_export_bundle_contains_only_custom_agents(client):
    created = client.post("/api/agents", json=_agent())
    assert created.status_code == 200

    exported = client.get("/api/agents/export")
    assert exported.status_code == 200
    bundle = exported.json()
    assert bundle["schema"] == "guiaagent.agents.v1"
    assert len(bundle["agents"]) == 1
    agent = bundle["agents"][0]
    assert agent["slug"] == "import-editor"
    assert agent["tools"] == ["guia_read_file"]
    assert agent["system_prompt"] == "You are a concise copy editor."
    assert all(item["slug"] != "orchestrator" for item in bundle["agents"])


def test_import_single_agent_derived_slug(client):
    response = client.post(
        "/api/agents/import",
        json={"payload": _agent(name="Desk Reviewer", tools=["guia_list_files"])},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    assert data["imported"][0]["slug"] == "desk-reviewer"

    agent = next(
        item for item in client.get("/api/agents").json() if item["slug"] == "desk-reviewer"
    )
    assert agent["tools"] == ["guia_list_files"]


def test_import_rejects_unknown_tool_id(client):
    response = client.post(
        "/api/agents/import",
        json={"payload": _agent(tools=["guia_read_file", "guia_delete_everything"])},
    )
    assert response.status_code == 400
    assert "Unknown tool ID" in response.json()["detail"]
    assert all(agent["slug"] != "import-editor" for agent in client.get("/api/agents").json())


def test_import_rejects_unknown_mcp_server_id(client):
    server = client.post(
        "/api/mcp/servers", json={"name": "Fake", "command": "python", "args": ["-m", "x"]}
    ).json()

    response = client.post(
        "/api/agents/import",
        json={"payload": _agent(mcp_servers=[server["id"], "does-not-exist"])},
    )
    assert response.status_code == 400
    assert "Unknown MCP server ID" in response.json()["detail"]


def test_import_accepts_known_mcp_server_id(client):
    server = client.post(
        "/api/mcp/servers", json={"name": "Fake", "command": "python", "args": ["-m", "x"]}
    ).json()

    response = client.post(
        "/api/agents/import",
        json={"payload": _agent(mcp_servers=[server["id"]])},
    )
    assert response.status_code == 200
    agent = next(
        item
        for item in client.get("/api/agents").json()
        if item["slug"] == "import-editor"
    )
    assert agent["mcp_servers"] == [server["id"]]


def test_import_rejects_duplicate_slug_without_overwrite(client):
    first = client.post("/api/agents/import", json={"payload": _agent()})
    assert first.status_code == 200

    second = client.post("/api/agents/import", json={"payload": _agent()})
    assert second.status_code == 400
    assert "already exists" in second.json()["detail"]


def test_import_overwrite_updates_existing_agent(client):
    client.post("/api/agents/import", json={"payload": _agent()})
    updated = client.post(
        "/api/agents/import",
        json={"payload": _agent(system_prompt="You are a sharp editor."), "overwrite": True},
    )
    assert updated.status_code == 200
    assert updated.json()["skipped"][0]["slug"] == "import-editor"
    agent = next(
        item for item in client.get("/api/agents").json() if item["slug"] == "import-editor"
    )
    assert agent["system_prompt"] == "You are a sharp editor."


def test_import_bundle_with_mixed_results(client):
    response = client.post(
        "/api/agents/import",
        json={
            "payload": {
                "agents": [
                    _agent(name="Good One"),
                    _agent(name="Bad One", tools=["not-a-tool"]),
                ]
            }
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["imported"]) == 1
    assert data["imported"][0]["slug"] == "good-one"
    assert len(data["errors"]) == 1
    assert data["errors"][0]["index"] == 1


def test_import_rejects_malformed_body(client):
    response = client.post("/api/agents/import", json={"payload": {"agents": "nope"}})
    assert response.status_code == 400


def test_single_agent_export_round_trip(client):
    created = client.post("/api/agents", json=_agent(name="Round Trip")).json()
    exported = client.get(f"/api/agents/{created['id']}/export")
    assert exported.status_code == 200
    payload = exported.json()
    assert payload["schema"] == "guiaagent.agent.v1"
    assert payload["slug"] == "round-trip"

    # Export is portable: remove the original, then restore it from the file.
    assert client.delete(f"/api/agents/{created['id']}").status_code == 200
    imported = client.post("/api/agents/import", json={"payload": payload})
    assert imported.status_code == 200
    restored = next(
        item for item in client.get("/api/agents").json() if item["slug"] == "round-trip"
    )
    assert restored["tools"] == ["guia_read_file"]
    assert restored["system_prompt"] == "You are a concise copy editor."


def test_lite_mode_blocks_import_and_export(client):
    client.put(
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
    assert client.get("/api/agents/export").status_code == 403
    assert (
        client.post(
            "/api/agents/import", json={"payload": _agent()}
        ).status_code
        == 403
    )