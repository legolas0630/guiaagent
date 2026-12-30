"""Tests for session tags, pinning, client relinking, and reusable text snippets library."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_session_pinning_tags_and_relinking(client):
    c = client.post("/api/clients", json={"name": "Elena Cruz", "currency": "MXN"}).json()
    s1 = client.post(
        "/api/sessions",
        json={"input_text": "Necesito una landing page sencilla.", "locale": "es"},
    ).json()
    s2 = client.post(
        "/api/sessions",
        json={"input_text": "Necesito una tienda en línea.", "locale": "es"},
    ).json()

    assert s1["pinned"] is False
    assert s1["tags"] == []

    # Pin s1, add tags (including duplicates/whitespace that should normalize), and link client
    patched = client.patch(
        f"/api/sessions/{s1['id']}",
        json={
            "pinned": True,
            "tags": [" Urgente ", "web", "urgente", ""],
            "client_id": c["id"],
        },
    )
    assert patched.status_code == 200
    updated = patched.json()
    assert updated["pinned"] is True
    assert updated["tags"] == ["urgente", "web"]
    assert updated["client_id"] == c["id"]

    # Pinned session s1 must sort ahead of newer s2
    listed = client.get("/api/sessions").json()
    assert [item["id"] for item in listed] == [s1["id"], s2["id"]]

    # Filter by tag and pinned
    by_tag = client.get("/api/sessions?tag=web").json()
    assert [item["id"] for item in by_tag] == [s1["id"]]

    by_pinned = client.get("/api/sessions?pinned=true").json()
    assert [item["id"] for item in by_pinned] == [s1["id"]]


def test_snippets_crud_search_and_backup(client):
    created = client.post(
        "/api/snippets",
        json={
            "title": "Política de revisiones",
            "category": "terms",
            "locale": "es",
            "body": "Incluye 2 rondas de cambios menores sin costo adicional.",
        },
    )
    assert created.status_code == 201
    snippet = created.json()
    assert snippet["title"] == "Política de revisiones"
    assert snippet["category"] == "terms"

    listed = client.get("/api/snippets").json()
    assert len(listed) == 1

    filtered = client.get("/api/snippets?category=terms&search=rondas").json()
    assert len(filtered) == 1
    assert client.get("/api/snippets?category=billing").json() == []

    updated = client.patch(
        f"/api/snippets/{snippet['id']}",
        json={"body": "Incluye 3 rondas de cambios menores."},
    )
    assert updated.status_code == 200
    assert "3 rondas" in updated.json()["body"]

    # Workspace export/import includes snippets
    bundle = client.get("/api/export").json()
    assert len(bundle["snippets"]) == 1

    assert client.delete(f"/api/snippets/{snippet['id']}").status_code == 200
    assert client.get("/api/snippets").json() == []

    restored = client.post("/api/sessions/import-bundle", json={"payload": bundle, "replace": False})
    assert restored.status_code == 200
    assert restored.json()["snippets_restored"] == 1
    assert len(client.get("/api/snippets").json()) == 1
