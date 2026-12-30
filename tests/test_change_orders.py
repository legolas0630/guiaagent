"""Tests for scope change / addendum generator, lifecycle, and export inclusion."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_change_order_create_approve_delete_and_html_export(client):
    session = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una landing page corporativa. Presupuesto $30,000 MXN.",
            "locale": "es",
        },
    ).json()
    assert session["change_orders"] == []

    # Create addendum with explicit price and timeline impact
    created = client.post(
        f"/api/sessions/{session['id']}/change-orders",
        json={
            "request_text": "Agregar integración con pasarela de pagos Stripe y página de checkout.",
            "price_delta": "+$8,000 MXN",
            "timeline_delta": "+4 días hábiles",
        },
    )
    assert created.status_code == 201
    updated = created.json()
    assert len(updated["change_orders"]) == 1
    order = updated["change_orders"][0]
    assert order["status"] == "draft"
    assert order["price_delta"] == "+$8,000 MXN"
    assert order["timeline_delta"] == "+4 días hábiles"
    assert "Stripe" in order["message_body"]
    assert "+$8,000 MXN" in order["message_body"]

    # Create a second addendum without price/timeline -> must use "Por confirmar"
    created2 = client.post(
        f"/api/sessions/{session['id']}/change-orders",
        json={"request_text": "Agregar sección de preguntas frecuentes."},
    )
    assert created2.status_code == 201
    order2 = created2.json()["change_orders"][1]
    assert order2["price_delta"] == "Por confirmar"
    assert order2["timeline_delta"] == "Por confirmar"

    # Approve first addendum
    patched = client.patch(
        f"/api/sessions/{session['id']}/change-orders/{order['id']}",
        json={"status": "approved", "price_delta": "+$9,000 MXN"},
    )
    assert patched.status_code == 200
    orders = patched.json()["change_orders"]
    assert orders[0]["status"] == "approved"
    assert orders[0]["price_delta"] == "+$9,000 MXN"

    # HTML export includes change orders section
    html_res = client.get(f"/api/sessions/{session['id']}/export.html")
    assert html_res.status_code == 200
    assert "+$9,000 MXN" in html_res.text
    assert "Stripe" in html_res.text

    # Delete second addendum
    deleted = client.delete(f"/api/sessions/{session['id']}/change-orders/{order2['id']}")
    assert deleted.status_code == 200
    assert len(deleted.json()["change_orders"]) == 1
    assert client.delete(f"/api/sessions/{session['id']}/change-orders/missing").status_code == 404


def test_change_order_portuguese_and_english_placeholders(client):
    s_pt = client.post(
        "/api/sessions",
        json={"input_text": "Preciso de um site institucional.", "locale": "pt"},
    ).json()
    res_pt = client.post(
        f"/api/sessions/{s_pt['id']}/change-orders",
        json={"request_text": "Adicionar blog multilíngue."},
    )
    assert res_pt.status_code == 201
    order_pt = res_pt.json()["change_orders"][0]
    assert order_pt["price_delta"] == "A confirmar"
    assert "blog multilíngue" in order_pt["message_body"]

    s_en = client.post(
        "/api/sessions",
        json={"input_text": "Need a marketing website.", "locale": "en"},
    ).json()
    res_en = client.post(
        f"/api/sessions/{s_en['id']}/change-orders",
        json={"request_text": "Add dark mode toggle."},
    )
    assert res_en.status_code == 201
    order_en = res_en.json()["change_orders"][0]
    assert order_en["price_delta"] == "TBD"
    assert "dark mode" in order_en["message_body"]
