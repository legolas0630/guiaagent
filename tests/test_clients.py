"""Tests for local client profiles directory, session linking, and backup inclusion."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_clients_crud_and_search(client):
    created = client.post(
        "/api/clients",
        json={
            "name": "Ana Torres",
            "company": "Estudio Norte",
            "email": "ana@estudionorte.mx",
            "phone": "+52 55 1234 5678",
            "locale": "es",
            "currency": "MXN",
            "notes": "Prefiere entregas los viernes.",
        },
    )
    assert created.status_code == 201
    record = created.json()
    assert record["name"] == "Ana Torres"
    assert record["company"] == "Estudio Norte"
    assert record["currency"] == "MXN"

    listed = client.get("/api/clients").json()
    assert len(listed) == 1
    assert listed[0]["session_count"] == 0

    searched = client.get("/api/clients?search=Norte").json()
    assert len(searched) == 1
    assert client.get("/api/clients?search=nobody").json() == []

    updated = client.patch(
        f"/api/clients/{record['id']}",
        json={"notes": "Prefiere entregas los jueves.", "currency": "USD"},
    )
    assert updated.status_code == 200
    assert updated.json()["notes"] == "Prefiere entregas los jueves."
    assert updated.json()["currency"] == "USD"

    deleted = client.delete(f"/api/clients/{record['id']}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}
    assert client.get("/api/clients").json() == []
    assert client.delete("/api/clients/missing").status_code == 404


def test_session_linked_to_client_personalizes_draft_and_filters(client):
    c = client.post(
        "/api/clients",
        json={
            "name": "Carlos Méndez",
            "company": "Café Altura",
            "locale": "es",
            "currency": "COP",
            "notes": "Facturación con 15 días de plazo.",
        },
    ).json()

    s1 = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una tienda en línea para nuestra cafetería. Presupuesto $4,000,000 COP.",
            "locale": "es",
            "client_id": c["id"],
        },
    )
    assert s1.status_code == 200
    session = s1.json()
    assert session["client_id"] == c["id"]
    assert session["extraction"]["client_name"] == "Carlos Méndez"
    assert "Hola Carlos Méndez" in session["draft"]["body"]
    assert "Facturación con 15 días de plazo." in session["draft"]["body"]

    # Unlinked session
    client.post("/api/sessions", json={"input_text": "Logo sencillo.", "locale": "es"})

    filtered = client.get(f"/api/sessions?client_id={c['id']}").json()
    assert [item["id"] for item in filtered] == [session["id"]]

    client_sessions = client.get(f"/api/clients/{c['id']}/sessions").json()
    assert [item["id"] for item in client_sessions] == [session["id"]]

    listed_clients = client.get("/api/clients").json()
    assert listed_clients[0]["session_count"] == 1

    # Deleting client unlinks sessions rather than deleting them
    assert client.delete(f"/api/clients/{c['id']}").status_code == 200
    still_there = client.get(f"/api/sessions/{session['id']}")
    assert still_there.status_code == 200
    assert still_there.json()["client_id"] is None


def test_workspace_backup_includes_and_restores_clients(client):
    c = client.post(
        "/api/clients",
        json={"name": "Beatriz Silva", "company": "Studio Sul", "locale": "pt", "currency": "BRL"},
    ).json()
    client.post(
        "/api/sessions",
        json={"input_text": "Preciso de uma landing page.", "locale": "pt", "client_id": c["id"]},
    )

    bundle = client.get("/api/export").json()
    assert len(bundle["clients"]) == 1
    assert bundle["clients"][0]["name"] == "Beatriz Silva"

    client.delete(f"/api/clients/{c['id']}")
    assert client.get("/api/clients").json() == []

    restored = client.post("/api/sessions/import-bundle", json={"payload": bundle, "replace": False})
    assert restored.status_code == 200
    assert restored.json()["clients_restored"] == 1
    assert len(client.get("/api/clients").json()) == 1
