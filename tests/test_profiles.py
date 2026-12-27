from fastapi.testclient import TestClient

from guiaagent.api import app


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    return TestClient(app)


def _set_profile(client, profile):
    response = client.put(
        "/api/settings",
        json={
            "base_url": "https://example.test/v1",
            "model": "test-model",
            "mock": True,
            "locale": "es",
            "mode": profile,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_bootstraps_full_profile(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        bootstrap = client.get("/api/bootstrap").json()
        assert bootstrap["profile"] == "full"
        assert set(bootstrap["capabilities"]) == {"core", "agents", "mcp"}
        assert {item["id"]: item["enabled"] for item in bootstrap["features"]} == {
            "core": True,
            "agents": True,
            "mcp": True,
        }


def test_core_profile_blocks_agents_mcp_and_audit_but_keeps_workflow(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        _set_profile(client, "lite")
        bootstrap = client.get("/api/bootstrap").json()
        assert bootstrap["profile"] == "lite"
        assert set(bootstrap["capabilities"]) == {"core"}

        assert client.get("/api/agents").status_code == 403
        assert client.get("/api/mcp/servers").status_code == 403
        assert client.get("/api/write-decisions").status_code == 403

        session = client.post(
            "/api/sessions", json={"input_text": "Build a landing page"}
        ).json()
        drafted = client.post(
            f"/api/sessions/{session['id']}/draft",
            json={"draft": {"subject": "Draft", "body": "Draft body"}},
        )
        assert drafted.status_code == 200
        assert drafted.json()["draft"]["body"] == "Draft body"


def test_agents_profile_allows_agents_but_not_mcp(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        _set_profile(client, "agents")
        bootstrap = client.get("/api/bootstrap").json()
        assert set(bootstrap["capabilities"]) == {"core", "agents"}

        assert client.get("/api/agents").status_code == 200
        assert client.get("/api/mcp/servers").status_code == 403
        assert client.get("/api/write-decisions").status_code == 200


def test_full_profile_restores_mcp(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        _set_profile(client, "full")
        assert client.get("/api/mcp/servers").status_code == 200


def test_settings_accepts_agents_and_lite_alias(tmp_path, monkeypatch):
    with _client(tmp_path, monkeypatch) as client:
        assert _set_profile(client, "agents")["mode"] == "agents"
        assert _set_profile(client, "core")["mode"] == "lite"
        assert _set_profile(client, "lite")["mode"] == "lite"