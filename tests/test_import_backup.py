from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _make_session(client):
    response = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page con formulario y blog. "
            "Presupuesto de $40,000 MXN para la próxima semana.",
            "locale": "es",
        },
    )
    assert response.status_code == 200
    return response.json()


def _draft(body):
    return {"draft": {"subject": "Landing", "body": body, "next_steps": ["Publicar"]}}


def test_import_backup_creates_new_session(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v2"))
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    client.post(
        f"/api/sessions/{session['id']}/quote-options/apply",
        json={"index": 1},
    )
    backup = client.get(f"/api/sessions/{session['id']}/export.json").json()

    response = client.post("/api/sessions/import", json={"payload": backup})
    assert response.status_code == 200
    imported = response.json()
    assert imported["session"]["id"] != session["id"]
    assert imported["session"]["draft"]["body"] == backup["session"]["draft"]["body"]
    assert imported["session"]["selected_quote"]["name"] == "Estándar"
    assert imported["revision_count"] == len(backup["draft_revisions"])


def test_import_invalid_backup_is_400(client):
    response = client.post("/api/sessions/import", json={"payload": {}})
    assert response.status_code == 400


def test_import_replace_existing_session(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("v2"))
    backup = client.get(f"/api/sessions/{session['id']}/export.json").json()

    client.post(f"/api/sessions/{session['id']}/draft", json=_draft("changed after backup"))
    response = client.post(
        "/api/sessions/import",
        json={"payload": backup, "replace": True},
    )
    assert response.status_code == 200
    imported = response.json()
    assert imported["session"]["id"] == session["id"]
    assert imported["replaced"] is True
    assert imported["session"]["draft"]["body"] == backup["session"]["draft"]["body"]
    assert imported["revision_count"] == len(backup["draft_revisions"])


def test_export_all_and_import_bundle(client):
    first = _make_session(client)
    second = _make_session(client)
    client.post(f"/api/sessions/{first['id']}/draft", json=_draft("first"))
    client.post(f"/api/sessions/{second['id']}/draft", json=_draft("second"))

    bundle = client.get("/api/export").json()
    assert len(bundle["sessions"]) == 2

    response = client.post("/api/sessions/import-bundle", json={"payload": bundle})
    assert response.status_code == 200
    imported = response.json()
    assert imported["imported"] == 2
    assert len(imported["session_ids"]) == 2

    restored = client.get(f"/api/sessions/{imported['session_ids'][0]}").json()
    assert restored["draft"]["body"] in {"first", "second"}


def test_import_bundle_invalid_is_400(client):
    response = client.post("/api/sessions/import-bundle", json={"payload": {}})
    assert response.status_code == 400


def test_export_includes_templates_and_memories(client):
    template = client.post(
        "/api/templates",
        json={
            "id": "backup-template",
            "name": "Backup template",
            "description": "Restored by the workspace backup",
            "prompt": {"es": "Plantilla de prueba", "en": "Test template"},
        },
    ).json()
    client.put("/api/memories", json={"key": "client", "value": "Acme"})

    backup = client.get("/api/export").json()
    assert any(
        item["id"] == template["id"] for item in backup["templates"]
    )
    assert {"key": "client", "value": "Acme"} in backup["memories"]

    client.delete(f"/api/templates/{template['id']}")
    client.delete("/api/memories/client")

    response = client.post(
        "/api/sessions/import-bundle",
        json={"payload": backup, "replace": True},
    )
    assert response.status_code == 200
    imported = response.json()
    assert imported["templates_imported"] == 1
    assert imported["memories_imported"] == 1
    templates = client.get("/api/templates").json()
    assert any(
        item["id"] == "backup-template" and item["name"] == "Backup template"
        for item in templates
    )
    assert client.get("/api/memories").json() == [
        {"key": "client", "value": "Acme"}
    ]


def test_import_bundle_replace_existing(client):
    first = _make_session(client)
    second = _make_session(client)
    client.post(f"/api/sessions/{first['id']}/draft", json=_draft("first"))
    client.post(f"/api/sessions/{second['id']}/draft", json=_draft("second"))
    backup = client.get("/api/export").json()

    client.post(f"/api/sessions/{first['id']}/draft", json=_draft("changed first"))
    client.post(f"/api/sessions/{second['id']}/draft", json=_draft("changed second"))

    response = client.post(
        "/api/sessions/import-bundle",
        json={"payload": backup, "replace": True},
    )
    assert response.status_code == 200
    imported = response.json()
    assert imported["imported"] == 2
    assert imported["replaced"] == 2
    assert set(imported["session_ids"]) == {first["id"], second["id"]}

    restored_first = client.get(f"/api/sessions/{first['id']}").json()
    restored_second = client.get(f"/api/sessions/{second['id']}").json()
    assert restored_first["draft"]["body"] == "first"
    assert restored_second["draft"]["body"] == "second"