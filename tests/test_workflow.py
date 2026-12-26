from fastapi.testclient import TestClient
import pytest
import json
from pathlib import Path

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
    runs = client.get(f"/api/agents/{agent['id']}/runs").json()
    assert runs
    assert "step_count" in runs[0]
    assert "tool_count" in runs[0]
    detail = client.get(f"/api/agent-runs/{data['run_id']}").json()
    assert "steps" in detail
    assert detail["step_count"] == len(detail["steps"])
    assert detail["tool_count"] == sum(
        1 for step in detail["steps"] if step.get("tool_name")
    )
    assert client.get("/api/agent-runs/missing").status_code == 404


def _workspace(tmp_path, files: dict[str, str]):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    for name, content in files.items():
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return workspace


def test_session_reads_bounded_context_files(client, tmp_path):
    workspace = _workspace(tmp_path, {"brief.txt": "Presupuesto: $25,000 MXN. Entrega en dos semanas."})
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page para mi estudio.",
            "locale": "es",
            "workspace_root": str(workspace),
            "context_files": ["brief.txt"],
        },
    )
    assert response.status_code == 200
    session = response.json()
    context = session["extraction"]["context_files"]
    assert len(context) == 1
    assert context[0]["path"] == "brief.txt"
    assert context[0]["ok"] is True
    assert context[0]["error"] is None
    assert "brief.txt" in session["draft"]["body"]


def test_missing_context_file_is_reported_not_fatal(client, tmp_path):
    workspace = _workspace(tmp_path, {"brief.txt": "Detalles del proyecto."})
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page.",
            "workspace_root": str(workspace),
            "context_files": ["nope.txt", "brief.txt"],
        },
    )
    assert response.status_code == 200
    context = {item["path"]: item for item in response.json()["extraction"]["context_files"]}
    assert context["nope.txt"]["ok"] is False
    assert "does not exist" in context["nope.txt"]["error"]
    assert context["brief.txt"]["ok"] is True


def test_context_files_outside_workspace_are_blocked(client, tmp_path):
    workspace = _workspace(tmp_path, {"brief.txt": "Interno."})
    outside = tmp_path / "outside.txt"
    outside.write_text("Secret context.", encoding="utf-8")
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page.",
            "workspace_root": str(workspace),
            "context_files": ["../outside.txt"],
        },
    )
    assert response.status_code == 200
    context = response.json()["extraction"]["context_files"]
    assert context[0]["ok"] is False
    assert "outside the workspace" in context[0]["error"]
    assert "Secret context" not in json.dumps(response.json())


def test_context_file_limit_is_enforced(client, tmp_path):
    workspace = _workspace(tmp_path, {f"f{i}.txt": "x" for i in range(9)})
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page.",
            "workspace_root": str(workspace),
            "context_files": [f"f{i}.txt" for i in range(9)],
        },
    )
    assert response.status_code == 400
    assert "At most 8" in response.json()["detail"]


def test_demo_extraction_uses_context_values_for_gaps(client, tmp_path):
    workspace = _workspace(
        tmp_path,
        {"brief.txt": "Presupuesto: $25,000 MXN. Entrega el 15 de diciembre."},
    )
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page para mi estudio.",
            "locale": "es",
            "workspace_root": str(workspace),
            "context_files": ["brief.txt"],
        },
    )
    assert response.status_code == 200
    extraction = response.json()["extraction"]
    assert extraction["budget"] == "$25,000 MXN"
    assert extraction["deadline"] == "15 de diciembre"
    assert "presupuesto" not in extraction["missing_info"]
    assert "fecha límite" not in extraction["missing_info"]
    assert "$25,000 MXN" in response.json()["draft"]["body"]


def test_request_values_win_over_context_values(client, tmp_path):
    workspace = _workspace(
        tmp_path,
        {"brief.txt": "Presupuesto: $25,000 MXN. Entrega el 15 de diciembre."},
    )
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page. Presupuesto: $90,000 MXN.",
            "locale": "es",
            "workspace_root": str(workspace),
            "context_files": ["brief.txt"],
        },
    )
    assert response.status_code == 200
    extraction = response.json()["extraction"]
    assert extraction["budget"] == "$90,000 MXN"
    assert "15 de diciembre" in extraction["deadline"] or "Por confirmar" in extraction["deadline"]


def test_context_output_is_deterministic_in_demo_mode(client, tmp_path):
    workspace = _workspace(tmp_path, {"brief.txt": "Detalles del proyecto."})
    payload = {
        "input_text": "Necesito una landing page para mi estudio.",
        "locale": "es",
        "workspace_root": str(workspace),
        "context_files": ["brief.txt"],
    }
    first = client.post("/api/sessions", json=payload).json()["draft"]["body"]
    second = client.post("/api/sessions", json=payload).json()["draft"]["body"]
    assert first == second


def test_real_workflow_sends_context_to_the_model(client, tmp_path, monkeypatch):
    import guiaagent.workflow as workflow_module
    from guiaagent import api as api_module
    from guiaagent.config import Settings

    workspace = _workspace(tmp_path, {"brief.txt": "Presupuesto: $25,000 MXN."})
    prompts: list[str] = []

    def fake_chat_json(settings, system, user):
        prompts.append(user)
        if len(prompts) == 1:
            return {"project": "Landing page", "deliverables": ["landing page"]}
        return {
            "subject": "Propuesta",
            "body": "Cuerpo con contexto.",
            "next_steps": ["Confirmar alcance"],
            "quote": None,
        }

    monkeypatch.setattr(workflow_module, "chat_json", fake_chat_json)
    monkeypatch.setattr(api_module, "load_settings", lambda: Settings(mock=False))

    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page.",
            "workspace_root": str(workspace),
            "context_files": ["brief.txt"],
        },
    )
    assert response.status_code == 200
    assert len(prompts) == 2
    assert "WORKSPACE CONTEXT" in prompts[0]
    assert "Presupuesto: $25,000 MXN." in prompts[0]
    assert "WORKSPACE CONTEXT" in prompts[1]


def test_workflow_never_uses_write_tools():
    import guiaagent.workflow as workflow_module

    source = Path(workflow_module.__file__).read_text(encoding="utf-8")
    assert "guia_write_file" not in source
    assert 'execute_tool("guia_write_file"' not in source