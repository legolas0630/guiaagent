"""Tests for session checklists, payment schedules, and printable HTML proposal export."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_session_auto_populates_and_updates_checklist(client):
    res = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page y un blog para mi estudio. Presupuesto por confirmar.",
            "locale": "es",
        },
    )
    assert res.status_code == 200
    session = res.json()
    checklist = session.get("checklist")
    assert isinstance(checklist, list)
    assert len(checklist) >= 2
    assert any(item["kind"] == "deliverable" for item in checklist)
    assert any(item["kind"] == "question" for item in checklist)
    assert all(item["done"] is False for item in checklist)

    # Toggle first item and add a custom item
    updated_items = [dict(item) for item in checklist]
    updated_items[0]["done"] = True
    updated_items.append({"id": "custom-1", "text": "Confirmar dominio", "kind": "task", "done": False})

    put_res = client.put(
        f"/api/sessions/{session['id']}/checklist",
        json={"items": updated_items},
    )
    assert put_res.status_code == 200
    saved = put_res.json()["checklist"]
    assert saved[0]["done"] is True
    assert any(item["text"] == "Confirmar dominio" for item in saved)


def test_payment_schedule_presets_custom_splits_and_validation(client):
    res = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una tienda en línea para mi marca. Presupuesto $40,000 MXN para fin de mes.",
            "locale": "es",
        },
    )
    session = res.json()

    sched_res = client.post(
        f"/api/sessions/{session['id']}/payment-schedule",
        json={"preset": "50-25-25"},
    )
    assert sched_res.status_code == 200
    schedule = sched_res.json()["payment_schedule"]
    assert schedule["preset"] == "50-25-25"
    assert schedule["currency"] == "MXN"
    assert schedule["total"] == 40000
    assert len(schedule["milestones"]) == 3
    assert [m["percent"] for m in schedule["milestones"]] == [50, 25, 25]
    assert [m["amount"] for m in schedule["milestones"]] == [20000, 10000, 10000]

    # Custom splits
    custom_res = client.post(
        f"/api/sessions/{session['id']}/payment-schedule",
        json={"splits": [60, 40]},
    )
    assert custom_res.status_code == 200
    custom_sched = custom_res.json()["payment_schedule"]
    assert [m["percent"] for m in custom_sched["milestones"]] == [60, 40]
    assert [m["amount"] for m in custom_sched["milestones"]] == [24000, 16000]

    # Invalid splits summing != 100 -> 400
    bad = client.post(
        f"/api/sessions/{session['id']}/payment-schedule",
        json={"splits": [50, 30]},
    )
    assert bad.status_code == 400


def test_printable_html_proposal_export_includes_sections_and_escapes_html(client):
    c = client.post(
        "/api/clients",
        json={"name": "Lucía <script>alert(1)</script>", "company": "Taller Sol", "currency": "MXN"},
    ).json()
    session = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page corporativa. Presupuesto $30,000 MXN para el 20 de mayo.",
            "locale": "es",
            "client_id": c["id"],
        },
    ).json()
    client.post(f"/api/sessions/{session['id']}/payment-schedule", json={"preset": "50-50"})

    html_res = client.get(f"/api/sessions/{session['id']}/export.html")
    assert html_res.status_code == 200
    assert "text/html" in html_res.headers["content-type"]
    body = html_res.text
    assert "@media print" in body
    assert "window.print()" in body
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "Taller Sol" in body
    assert "50%" in body
    assert "15,000" in body
    assert client.get("/api/sessions/nonexistent/export.html").status_code == 404
