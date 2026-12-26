from fastapi.testclient import TestClient
import json
import pytest

from guiaagent import db
from guiaagent.api import app
from guiaagent.config import Settings
import guiaagent.runner as runner


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _agent(client):
    return next(
        item
        for item in client.get("/api/agents").json()
        if item["slug"] == "orchestrator"
    )


def _pending_run(client, workspace, content="hello"):
    agent = _agent(client)
    run_id = db.create_agent_run(agent["id"], "write a file")
    staged = db.stage_pending_write(
        run_id,
        "guia_write_file",
        {"path": "notes.txt", "content": content},
        str(workspace),
        "--- before\n+++ after\n+hello",
    )
    pending_result = {
        "ok": True,
        "pending": True,
        "write_id": staged["id"],
        "path": "notes.txt",
        "diff": "--- before\n+++ after\n+hello",
    }
    db.add_agent_step(
        run_id,
        1,
        role="tool",
        content=json.dumps(pending_result, ensure_ascii=False),
        tool_name="guia_write_file",
        tool_args={"path": "notes.txt", "content": content},
        tool_result=pending_result,
    )
    return run_id, staged


def test_runner_stages_write_for_approval(client, tmp_path, monkeypatch):
    agent = _agent(client)

    def fake_chat(settings, messages, tools, **kwargs):
        return "", [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "guia_write_file",
                    "arguments": json.dumps(
                        {"path": "notes.txt", "content": "hello"}
                    ),
                },
            }
        ]

    monkeypatch.setattr(runner, "chat_tool_call", fake_chat)
    result = runner.run_agent(
        Settings(),
        agent,
        "write a file",
        workspace_root=str(tmp_path),
        allow_writes=True,
    )
    assert result["status"] == "awaiting_approval"
    assert result["pending_writes"][0]["args"]["path"] == "notes.txt"
    assert not (tmp_path / "notes.txt").exists()


def test_pending_write_approval_executes_and_completes_run(client, tmp_path):
    run_id, staged = _pending_run(client, tmp_path)
    response = client.post(f"/api/agent-runs/{run_id}/writes/{staged['id']}/approve")
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "completed"
    assert run["response"] == "Writes approved."
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "hello"
    assert run["pending_writes"][0]["status"] == "approved"
    tool_step = next(
        step for step in run["steps"] if step.get("tool_name") == "guia_write_file"
    )
    assert tool_step["tool_result"]["ok"] is True
    assert tool_step["tool_result"]["result"]["path"].endswith("notes.txt")


def test_pending_write_reject_keeps_file_untouched(client, tmp_path):
    run_id, staged = _pending_run(client, tmp_path)
    response = client.post(f"/api/agent-runs/{run_id}/writes/{staged['id']}/reject")
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "completed"
    assert run["response"] == "Writes rejected."
    assert not (tmp_path / "notes.txt").exists()
    assert run["pending_writes"][0]["status"] == "rejected"