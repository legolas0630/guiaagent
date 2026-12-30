"""Tests for session search/filter, delete, editable follow-up sequences, and safe workspace file picker."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _create(client, text, locale="es"):
    resp = client.post("/api/sessions", json={"input_text": text, "locale": locale})
    assert resp.status_code == 200
    return resp.json()


def test_sessions_search_and_status_filter(client):
    s1 = _create(client, "Landing page para estudio de arquitectura en CDMX.", "es")
    s2 = _create(client, "Mobile app for bakery shift scheduling.", "en")
    client.post(f"/api/sessions/{s1['id']}/approve", json={"note": "OK"})

    all_sessions = client.get("/api/sessions").json()
    assert len(all_sessions) == 2

    approved = client.get("/api/sessions?status=approved").json()
    assert [item["id"] for item in approved] == [s1["id"]]

    ready = client.get("/api/sessions?status=ready").json()
    assert [item["id"] for item in ready] == [s2["id"]]

    searched = client.get("/api/sessions?search=bakery").json()
    assert [item["id"] for item in searched] == [s2["id"]]

    by_locale = client.get("/api/sessions?locale=en").json()
    assert [item["id"] for item in by_locale] == [s2["id"]]


def test_delete_session_removes_session_and_returns_404_when_missing(client):
    session = _create(client, "Logo para café local.")
    deleted = client.delete(f"/api/sessions/{session['id']}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}
    assert client.get(f"/api/sessions/{session['id']}").status_code == 404
    assert client.delete("/api/sessions/missing").status_code == 404


def test_followup_sequence_can_be_edited_and_saved(client):
    session = _create(client, "Landing page para estudio. Presupuesto $40,000 MXN.")
    created = client.post(
        f"/api/sessions/{session['id']}/followup-sequence",
        json={"steps": 3},
    ).json()
    seq = created["followup_sequence"]
    seq["steps"][0]["body"] = "Mensaje editado a mano para el día 2."

    saved = client.put(
        f"/api/sessions/{session['id']}/followup-sequence",
        json={"sequence": seq},
    )
    assert saved.status_code == 200
    assert saved.json()["followup_sequence"]["steps"][0]["body"] == "Mensaje editado a mano para el día 2."

    reloaded = client.get(f"/api/sessions/{session['id']}").json()
    assert reloaded["followup_sequence"]["steps"][0]["body"] == "Mensaje editado a mano para el día 2."
    assert client.put("/api/sessions/missing/followup-sequence", json={"sequence": seq}).status_code == 404


def test_workspace_file_browser_lists_safe_files_and_blocks_traversal(client, tmp_path):
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "brief.txt").write_text("Brief", encoding="utf-8")
    (ws / "docs").mkdir()
    (ws / "docs" / "scope.md").write_text("Scope", encoding="utf-8")
    (ws / ".git").mkdir()
    (ws / ".git" / "config").write_text("secret", encoding="utf-8")

    resp = client.get("/api/workspace/files", params={"root": str(ws)})
    assert resp.status_code == 200
    data = resp.json()
    names = {entry["name"] for entry in data["entries"]}
    assert "brief.txt" in names
    assert "docs" in names
    assert ".git" not in names

    nested = client.get("/api/workspace/files", params={"root": str(ws), "path": "docs"})
    assert nested.status_code == 200
    assert any(entry["path"] == "docs/scope.md" for entry in nested.json()["entries"])

    blocked = client.get("/api/workspace/files", params={"root": str(ws), "path": ".."})
    assert blocked.status_code == 400
