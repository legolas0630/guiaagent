"""Tests for per-session time tracking, effective hourly rate calculation, and analytics rollup."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_time_entries_crud_effective_hourly_rate_and_analytics(client):
    session = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page corporativa. Presupuesto $40,000 MXN.",
            "locale": "es",
        },
    ).json()

    # Empty state
    empty = client.get(f"/api/sessions/{session['id']}/time-entries")
    assert empty.status_code == 200
    assert empty.json()["total_minutes"] == 0
    assert empty.json()["effective_hourly_rate"] is None

    # Validation
    assert (
        client.post(
            f"/api/sessions/{session['id']}/time-entries",
            json={"description": "Diseño", "minutes": 0},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/sessions/{session['id']}/time-entries",
            json={"description": "   ", "minutes": 30},
        ).status_code
        == 400
    )

    # Log 90m billable + 30m billable = 120m (2h) + 60m non-billable = 180m total
    e1 = client.post(
        f"/api/sessions/{session['id']}/time-entries",
        json={"description": "Wireframes iniciales", "minutes": 90, "billable": True},
    )
    assert e1.status_code == 201
    entry_id = e1.json()["entry"]["id"]

    e2 = client.post(
        f"/api/sessions/{session['id']}/time-entries",
        json={"description": "Maquetación responsive", "minutes": 30, "billable": True},
    )
    assert e2.status_code == 201

    e3 = client.post(
        f"/api/sessions/{session['id']}/time-entries",
        json={"description": "Administración interna", "minutes": 60, "billable": False},
    )
    assert e3.status_code == 201

    summary = client.get(f"/api/sessions/{session['id']}/time-entries").json()
    assert len(summary["entries"]) == 3
    assert summary["total_minutes"] == 180
    assert summary["billable_minutes"] == 120
    assert summary["total_hours"] == 3.0
    assert summary["estimated_budget"] == 40000
    assert summary["currency"] == "MXN"
    assert summary["effective_hourly_rate"] == 20000.0

    # Analytics includes time_tracked rollup
    analytics = client.get("/api/analytics").json()
    assert analytics["time_tracked"]["total_minutes"] == 180
    assert analytics["time_tracked"]["billable_minutes"] == 120
    assert analytics["time_tracked"]["total_hours"] == 3.0

    # Delete first entry -> 30m billable remaining -> 0.5h -> 80000/h
    deleted = client.delete(f"/api/sessions/{session['id']}/time-entries/{entry_id}")
    assert deleted.status_code == 200
    assert deleted.json()["billable_minutes"] == 30
    assert deleted.json()["effective_hourly_rate"] == 80000.0
    assert (
        client.delete(f"/api/sessions/{session['id']}/time-entries/missing").status_code
        == 404
    )
