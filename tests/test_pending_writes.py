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


def test_pending_write_reject_accepts_reason(client, tmp_path):
    run_id, staged = _pending_run(client, tmp_path, content="reasoned")
    response = client.post(
        f"/api/agent-runs/{run_id}/writes/{staged['id']}/reject",
        json={"reason": "Needs client sign-off"},
    )
    assert response.status_code == 200
    run = response.json()
    assert run["response"] == "Writes rejected."
    assert not (tmp_path / "notes.txt").exists()
    assert run["pending_writes"][0]["status"] == "rejected"
    assert run["pending_writes"][0]["result"]["error"] == "Needs client sign-off"

    decisions = client.get("/api/write-decisions?limit=100").json()["writes"]
    assert len(decisions) == 1
    assert decisions[0]["result"]["error"] == "Needs client sign-off"
    assert decisions[0]["status"] == "rejected"


def test_write_decisions_export_schema(client, tmp_path):
    approved_run, approved_write = _pending_run(client, tmp_path, content="one")
    rejected_run, rejected_write = _pending_run(client, tmp_path, content="two")
    client.post(
        f"/api/agent-runs/{approved_run}/writes/{approved_write['id']}/approve"
    )
    client.post(
        f"/api/agent-runs/{rejected_run}/writes/{rejected_write['id']}/reject",
        json={"reason": "Out of scope"},
    )
    response = client.get("/api/write-decisions/export?limit=500")
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema"] == "guiaagent.write-decisions/1"
    assert payload["count"] == 2
    assert payload["generated_at"]
    assert {item["status"] for item in payload["writes"]} == {
        "approved",
        "rejected",
    }
    assert any(
        item["result"].get("error") == "Out of scope"
        for item in payload["writes"]
    )


def test_write_decisions_include_approved_and_rejected(client, tmp_path):
    approved_run, approved_write = _pending_run(client, tmp_path, content="first")
    rejected_run, rejected_write = _pending_run(client, tmp_path, content="second")
    approved = client.post(
        f"/api/agent-runs/{approved_run}/writes/{approved_write['id']}/approve"
    )
    rejected = client.post(
        f"/api/agent-runs/{rejected_run}/writes/{rejected_write['id']}/reject"
    )
    assert approved.status_code == 200
    assert rejected.status_code == 200

    response = client.get("/api/write-decisions?limit=100")
    assert response.status_code == 200
    writes = response.json()["writes"]
    assert len(writes) == 2
    by_run = {item["run_id"]: item for item in writes}
    assert by_run[approved_run]["status"] == "approved"
    assert by_run[approved_run]["decided_at"]
    assert by_run[approved_run]["result"]["ok"] is True
    assert by_run[approved_run]["result"]["result"]["path"].endswith("notes.txt")
    assert by_run[rejected_run]["status"] == "rejected"
    assert by_run[rejected_run]["decided_at"]
    assert by_run[rejected_run]["result"]["error"] == "Write rejected."

    pending_run, pending_write = _pending_run(client, tmp_path, content="third")
    assert pending_write["status"] == "pending"
    assert pending_run not in by_run
    response = client.get("/api/write-decisions?limit=100")
    assert len(response.json()["writes"]) == 2


def _multi_pending_run(client, workspace, files):
    agent = _agent(client)
    run_id = db.create_agent_run(agent["id"], "write multiple files")
    staged_list = []
    for idx, (path, content) in enumerate(files, start=1):
        staged = db.stage_pending_write(
            run_id,
            "guia_write_file",
            {"path": path, "content": content},
            str(workspace),
            f"--- before\n+++ after\n+{content}",
        )
        pending_result = {
            "ok": True,
            "pending": True,
            "write_id": staged["id"],
            "path": path,
            "diff": staged["diff"],
        }
        db.add_agent_step(
            run_id,
            idx,
            role="tool",
            content=json.dumps(pending_result, ensure_ascii=False),
            tool_name="guia_write_file",
            tool_args={"path": path, "content": content},
            tool_result=pending_result,
        )
        staged_list.append(staged)
    return run_id, staged_list


def test_approve_all_pending_writes_executes_every_file(client, tmp_path):
    run_id, _ = _multi_pending_run(
        client,
        tmp_path,
        [("a.txt", "alpha"), ("b.txt", "beta")],
    )
    response = client.post(f"/api/agent-runs/{run_id}/writes/approve-all")
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "completed"
    assert run["response"] == "Writes approved."
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "alpha"
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "beta"
    assert all(item["status"] == "approved" for item in run["pending_writes"])


def test_reject_all_pending_writes_stores_reason_and_leaves_files_untouched(client, tmp_path):
    run_id, _ = _multi_pending_run(
        client,
        tmp_path,
        [("c.txt", "gamma"), ("d.txt", "delta")],
    )
    response = client.post(
        f"/api/agent-runs/{run_id}/writes/reject-all",
        json={"reason": "Wrong target folder"},
    )
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "completed"
    assert run["response"] == "Writes rejected."
    assert not (tmp_path / "c.txt").exists()
    assert not (tmp_path / "d.txt").exists()
    assert all(item["status"] == "rejected" for item in run["pending_writes"])
    assert all(
        item["result"]["error"] == "Wrong target folder"
        for item in run["pending_writes"]
    )


def test_batch_write_action_returns_400_when_none_pending(client, tmp_path):
    run_id, staged = _pending_run(client, tmp_path, content="done")
    client.post(f"/api/agent-runs/{run_id}/writes/{staged['id']}/approve")
    assert client.post(f"/api/agent-runs/{run_id}/writes/approve-all").status_code == 400
    assert client.post(f"/api/agent-runs/{run_id}/writes/reject-all").status_code == 400


def test_write_decisions_supports_filters_and_summary(client, tmp_path):
    run_a, write_a = _pending_run(client, tmp_path, content="one")
    run_b, _ = _multi_pending_run(client, tmp_path, [("proposal.md", "two")])
    client.post(f"/api/agent-runs/{run_a}/writes/{write_a['id']}/approve")
    client.post(
        f"/api/agent-runs/{run_b}/writes/reject-all",
        json={"reason": "Hold off on proposal"},
    )

    all_resp = client.get("/api/write-decisions?limit=100").json()
    assert all_resp["summary"] == {"total": 2, "approved": 1, "rejected": 1}

    only_rejected = client.get("/api/write-decisions?decision=rejected").json()
    assert len(only_rejected["writes"]) == 1
    assert only_rejected["writes"][0]["status"] == "rejected"
    assert only_rejected["summary"] == {"total": 1, "approved": 0, "rejected": 1}

    searched = client.get("/api/write-decisions?search=proposal").json()
    assert len(searched["writes"]) == 1
    assert searched["writes"][0]["args"]["path"] == "proposal.md"

    exported = client.get("/api/write-decisions/export?decision=approved").json()
    assert exported["count"] == 1
    assert exported["summary"] == {"total": 1, "approved": 1, "rejected": 0}