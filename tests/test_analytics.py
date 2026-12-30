"""Tests for local workspace pipeline analytics endpoint and calculations."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_analytics_empty_workspace(client):
    res = client.get("/api/analytics")
    assert res.status_code == 200
    data = res.json()
    assert data["sessions"]["total"] == 0
    assert data["sessions"]["approved"] == 0
    assert data["sessions"]["approval_rate"] == 0.0
    assert data["pipeline_by_currency"] == {}
    assert data["counts"]["clients"] == 0
    assert data["counts"]["memories"] == 0
    assert data["write_decisions"] == {"approved": 0, "rejected": 0}


def test_analytics_aggregates_sessions_pipeline_templates_and_counts(client):
    c = client.post("/api/clients", json={"name": "Sofía", "currency": "MXN"}).json()
    client.put("/api/memories", json={"key": "tarifa", "value": "800 MXN/h"})

    s1 = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page. Presupuesto $40,000 MXN.",
            "locale": "es",
            "template_id": "scoping",
            "client_id": c["id"],
        },
    ).json()
    client.post(f"/api/sessions/{s1['id']}/approve", json={"note": "Listo"})

    s2 = client.post(
        "/api/sessions",
        json={
            "input_text": "Preciso de um site institucional. Orçamento R$ 12.000 BRL.",
            "locale": "pt",
            "template_id": "scoping",
        },
    ).json()
    client.post(f"/api/sessions/{s2['id']}/changes", json={"note": "Ajustar prazo"})

    # Session with unknown budget should not break currency totals
    client.post(
        "/api/sessions",
        json={"input_text": "Need an advisory call next week.", "locale": "en"},
    )

    res = client.get("/api/analytics")
    assert res.status_code == 200
    data = res.json()

    assert data["sessions"]["total"] == 3
    assert data["sessions"]["approved"] == 1
    assert data["sessions"]["changes_requested"] == 1
    assert data["sessions"]["ready"] == 1
    assert data["sessions"]["approval_rate"] == pytest.approx(33.3, abs=0.2)

    assert data["pipeline_by_currency"]["MXN"] == 40000
    assert data["pipeline_by_currency"]["BRL"] == 12000
    assert data["by_locale"] == {"es": 1, "pt": 1, "en": 1}
    assert data["top_templates"][0]["id"] == "scoping"
    assert data["top_templates"][0]["count"] == 2
    assert data["counts"]["clients"] == 1
    assert data["counts"]["memories"] == 1
