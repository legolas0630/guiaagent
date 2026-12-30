"""Tests for Spanish-first LatAm tuning and Portuguese (pt) full-stack support."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app
from guiaagent.templates import TEMPLATES


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_latam_spanish_currencies_and_deadlines_extract_accurately(client):
    cases = [
        (
            "Necesito una tienda en línea para mi marca en Bogotá. Presupuesto de $4,500,000 COP para fin de mes.",
            "4,500,000 COP",
            "fin de mes",
            "COP",
        ),
        (
            "Quiero un sitio web con catálogo para la próxima semana. Presupuesto aproximado de S/ 3,200 PEN.",
            "3,200 PEN",
            "próxima semana",
            "PEN",
        ),
        (
            "Busco automatización CRM para mi clínica antes de la quincena. Presupuesto $850,000 CLP.",
            "850,000 CLP",
            "quincena",
            "CLP",
        ),
    ]
    for prompt, expected_budget, expected_deadline, expected_currency in cases:
        resp = client.post("/api/sessions", json={"input_text": prompt, "locale": "es"})
        assert resp.status_code == 200
        session = resp.json()
        assert expected_budget in session["extraction"]["budget"]
        assert expected_deadline in session["extraction"]["deadline"].lower()
        assert session["draft"]["quote"]["currency"] == expected_currency


def test_portuguese_workflow_extract_draft_followup_sequence_and_quotes(client):
    resp = client.post(
        "/api/sessions",
        json={
            "input_text": (
                "Preciso de uma landing page para meu estúdio de arquitetura em São Paulo, "
                "com formulário de contato. Prazo para 20 de janeiro. Orçamento de R$ 8,000 BRL."
            ),
            "locale": "pt",
        },
    )
    assert resp.status_code == 200
    session = resp.json()
    assert session["locale"] == "pt"
    assert "8,000" in session["extraction"]["budget"]
    assert "20 de janeiro" in session["extraction"]["deadline"].lower()
    assert "Olá" in session["draft"]["body"]
    assert session["draft"]["quote"]["currency"] == "BRL"

    followup = client.post(
        f"/api/sessions/{session['id']}/followup",
        json={"note": "Confirmar reunião de sexta."},
    ).json()["followup"]
    assert "Olá" in followup["body"]
    assert "Confirmar reunião de sexta." in followup["body"]

    seq = client.post(
        f"/api/sessions/{session['id']}/followup-sequence",
        json={"steps": 3},
    ).json()["followup_sequence"]
    assert len(seq["steps"]) == 3
    assert "Dia 2" in seq["steps"][0]["label"]

    quotes = client.post(
        f"/api/sessions/{session['id']}/quote-options",
        json={},
    ).json()["quote_options"]
    assert [opt["name"] for opt in quotes["options"]] == ["Essencial", "Padrão", "Premium"]
    assert quotes["recommendation"] == "Padrão"
    assert "BRL" in quotes["options"][1]["investment"]


def test_portuguese_missing_placeholders_and_scoping_template(client):
    resp = client.post(
        "/api/sessions",
        json={
            "input_text": "Quero um aplicativo de agenda para minha clínica.",
            "locale": "pt",
            "template_id": "scoping",
        },
    )
    assert resp.status_code == 200
    session = resp.json()
    assert session["extraction"]["budget"] == "A confirmar"
    assert session["extraction"]["deadline"] == "A confirmar"
    assert "## No escopo" in session["draft"]["body"]
    assert "## Fora de escopo" in session["draft"]["body"]


def test_builtin_templates_include_portuguese_prompts_and_ui_supports_pt():
    for template in TEMPLATES:
        assert template["prompt"].get("pt"), f"{template['id']} missing pt prompt"

    web = Path(__file__).resolve().parent.parent / "web"
    for page in ("index.html", "lite.html"):
        html = (web / page).read_text(encoding="utf-8")
        assert '<option value="pt">' in html, page
    app_js = (web / "app.js").read_text(encoding="utf-8")
    assert "  pt: {" in app_js
