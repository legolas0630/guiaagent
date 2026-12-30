"""Tests for v0.2 additional workflows: scoping, project notes, follow-up sequences, and quote comparison."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _make_session(client, locale="es", template_id=None):
    payload = {
        "input_text": (
            "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
            "Quiero publicarla para la semana del 15 de diciembre. "
            "Presupuesto aproximado de $40,000 MXN."
        ),
        "locale": locale,
    }
    if template_id:
        payload["template_id"] = template_id
    response = client.post("/api/sessions", json=payload)
    assert response.status_code == 200
    return response.json()


def test_builtin_scoping_and_project_notes_templates_exist(client):
    templates = client.get("/api/templates").json()
    by_id = {item["id"]: item for item in templates}
    assert "scoping" in by_id and by_id["scoping"]["source"] == "builtin"
    assert "project-notes" in by_id and by_id["project-notes"]["source"] == "builtin"


def test_scoping_template_generates_structured_scope_draft(client):
    es_session = _make_session(client, locale="es", template_id="scoping")
    es_body = es_session["draft"]["body"]
    assert "## En alcance" in es_body
    assert "## Fuera de alcance" in es_body
    assert "## Supuestos y riesgos" in es_body

    en_session = _make_session(client, locale="en", template_id="scoping")
    en_body = en_session["draft"]["body"]
    assert "## In scope" in en_body
    assert "## Out of scope" in en_body
    assert "## Assumptions & risks" in en_body


def test_project_notes_template_generates_structured_notes_draft(client):
    es_session = _make_session(client, locale="es", template_id="project-notes")
    es_body = es_session["draft"]["body"]
    assert "## Decisiones clave" in es_body
    assert "## Acciones pendientes" in es_body
    assert "## Preguntas abiertas" in es_body

    en_session = _make_session(client, locale="en", template_id="project-notes")
    en_body = en_session["draft"]["body"]
    assert "## Key decisions" in en_body
    assert "## Action items" in en_body
    assert "## Open questions" in en_body


def test_followup_sequence_creates_stores_duplicates_and_exports(client):
    session = _make_session(client, locale="es")
    response = client.post(
        f"/api/sessions/{session['id']}/followup-sequence",
        json={"note": "Confirmar fecha de inicio.", "steps": 3},
    )
    assert response.status_code == 200
    updated = response.json()
    seq = updated["followup_sequence"]
    assert seq["note"] == "Confirmar fecha de inicio."
    assert len(seq["steps"]) == 3
    assert [item["day_offset"] for item in seq["steps"]] == [2, 5, 10]
    assert all(item["subject"] and item["body"] for item in seq["steps"])
    assert "Confirmar fecha de inicio." in seq["steps"][0]["body"]

    reloaded = client.get(f"/api/sessions/{session['id']}").json()
    assert reloaded["followup_sequence"] == seq

    duplicated = client.post(f"/api/sessions/{session['id']}/duplicate").json()
    assert duplicated["session"]["followup_sequence"] == seq

    exported = client.post(f"/api/sessions/{session['id']}/export").json()["content"]
    assert "## Secuencia de seguimiento" in exported
    assert "Día 2" in exported


def test_followup_sequence_english_and_404(client):
    session = _make_session(client, locale="en")
    response = client.post(
        f"/api/sessions/{session['id']}/followup-sequence",
        json={"steps": 3},
    )
    assert response.status_code == 200
    steps = response.json()["followup_sequence"]["steps"]
    assert len(steps) == 3
    assert "Day 2" in steps[0]["label"]
    assert client.post("/api/sessions/missing/followup-sequence", json={}).status_code == 404


def test_quote_comparison_returns_structured_matrix(client):
    session = _make_session(client, locale="es")
    assert client.get(f"/api/sessions/{session['id']}/quote-comparison").status_code == 409

    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    response = client.get(f"/api/sessions/{session['id']}/quote-comparison")
    assert response.status_code == 200
    matrix = response.json()
    assert matrix["recommendation"] == "Estándar"
    assert len(matrix["rows"]) == 3
    assert [row["name"] for row in matrix["rows"]] == ["Esencial", "Estándar", "Premium"]
    assert [row["delta_vs_base"] for row in matrix["rows"]] == ["Base", "+25%", "+50%"]
    assert matrix["rows"][1]["recommended"] is True
    assert client.get("/api/sessions/missing/quote-comparison").status_code == 404
