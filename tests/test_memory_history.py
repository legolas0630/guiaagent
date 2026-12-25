from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _save(client, key, value):
    response = client.put("/api/memories", json={"key": key, "value": value})
    assert response.status_code == 200
    return response.json()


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


def test_memory_update_archives_previous_value(client):
    _save(client, "tone", "cercano")
    _save(client, "tone", "directo")

    history = client.get("/api/memories/tone/history").json()
    assert history["key"] == "tone"
    assert len(history["versions"]) == 1
    assert history["versions"][0]["value"] == "cercano"

    updated = client.put("/api/memories/tone", json={"value": "formal"})
    assert updated.status_code == 200
    assert {"key": "tone", "value": "formal"} in updated.json()

    history = client.get("/api/memories/tone/history").json()
    assert len(history["versions"]) == 2
    assert {version["value"] for version in history["versions"]} == {"cercano", "directo"}


def test_session_records_used_memories(client):
    _save(client, "tone", "directo")
    response = client.post("/api/sessions", json=_session_payload())
    assert response.status_code == 200
    assert response.json()["memories_used"] == [{"key": "tone", "value": "directo"}]


def test_memory_delete_removes_versions(client):
    _save(client, "tone", "cercano")
    _save(client, "tone", "directo")
    assert client.delete("/api/memories/tone").status_code == 200

    history = client.get("/api/memories/tone/history").json()
    assert history["versions"] == []
    assert client.put("/api/memories/tone", json={"value": "x"}).status_code == 404


def test_updating_missing_memory_returns_404(client):
    assert client.put("/api/memories/ausente", json={"value": "x"}).status_code == 404