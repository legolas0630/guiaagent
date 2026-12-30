from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app

SAMPLE = (
    "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
    "Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN."
)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _set_mode(client, mode):
    response = client.put(
        "/api/settings",
        json={
            "base_url": "https://example.invalid/v1",
            "model": "gpt-4o-mini",
            "mock": True,
            "locale": "es",
            "mode": mode,
        },
    )
    assert response.status_code == 200
    return response.json()


def _payload(**overrides):
    body = {
        "name": "Cotizacion premium",
        "description": "Enfoque de precio y alcance explícito.",
        "prompt": {
            "es": "Añade un enfoque de cotización: alcance, inversión y condiciones.",
            "en": "Use a quoting focus: scope, price, and terms.",
        }
    }
    body.update(overrides)
    return body


def _create(client, **overrides):
    return client.post("/api/templates", json=_payload(**overrides))


def test_saved_template_is_listed_separately_from_builtins(client):
    created = _create(client)
    assert created.status_code == 201
    body = created.json()
    assert body["id"] == "cotizacion-premium"
    assert body["source"] == "saved"
    assert body["prompt"]["es"].startswith("Añade un enfoque")

    from guiaagent.templates import TEMPLATES

    templates = client.get("/api/templates").json()
    by_id = {template["id"]: template for template in templates}
    assert by_id["landing-page"]["source"] == "builtin"
    assert by_id["cotizacion-premium"]["source"] == "saved"
    assert len(templates) == len(TEMPLATES) + 1


def test_saved_template_drives_demo_run_and_stays_deterministic(client):
    assert _create(client).status_code == 201

    first = client.post("/api/sessions", json={"input_text": SAMPLE, "template_id": "cotizacion-premium"})
    second = client.post("/api/sessions", json={"input_text": SAMPLE, "template_id": "cotizacion-premium"})
    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["extraction"]["template"]["id"] == "cotizacion-premium"
    assert first.json()["draft"]["template"]["name"] == "Cotizacion premium"
    assert "Enfoque: Cotizacion premium." in first.json()["draft"]["body"]
    assert first.json()["draft"] == second.json()["draft"]


def test_explicit_id_is_normalized_to_slug(client):
    response = _create(client, id="Premium Quote!")
    assert response.status_code == 201
    assert response.json()["id"] == "premium-quote"


def test_template_payload_validation(client):
    cases = {
        "missing name": {"name": "   "},
        "missing English prompt": {"prompt": {"es": "Solo español"}},
        "unknown prompt language": {"prompt": {"es": "a", "en": "b", "fr": "c"}},
        "id too long": {"id": "x" * 65},
        "prompt too long": {"prompt": {"es": "a" * 4001, "en": "b"}},
        "non-string prompt entry": {"prompt": {"es": "a", "en": 3}},
    }
    for label, overrides in cases.items():
        response = _create(client, **overrides)
        assert response.status_code == 400, label
        assert response.json()["detail"], label


def test_duplicate_and_builtin_ids_conflict(client):
    assert _create(client, id="ocupada").status_code == 201
    assert _create(client, id="ocupada").status_code == 409
    assert _create(client, id="landing-page").status_code == 409
    assert _create(client, id="brand-site").status_code == 409


def test_update_saved_template_and_builtin_is_immutable(client):
    assert _create(client).status_code == 201

    updated = client.put(
        "/api/templates/cotizacion-premium",
        json={
            "name": "Cotizacion estrategica",
            "description": "Actualizado.",
            "prompt": {"es": "Nuevo enfoque en español.", "en": "New focus in English."},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["id"] == "cotizacion-premium"
    assert updated.json()["name"] == "Cotizacion estrategica"

    session = client.post(
        "/api/sessions", json={"input_text": SAMPLE, "template_id": "cotizacion-premium"}
    )
    assert session.status_code == 200
    assert "Enfoque: Cotizacion estrategica." in session.json()["draft"]["body"]

    builtin = client.put(
        "/api/templates/landing-page",
        json={"name": "Hack", "prompt": {"es": "a", "en": "b"}},
    )
    assert builtin.status_code == 400
    assert "Built-in" in builtin.json()["detail"]

    # The body id cannot rename a template; the path id stays authoritative.
    renamed = client.put(
        "/api/templates/cotizacion-premium",
        json={"id": "otra-cosa", "name": "X", "prompt": {"es": "a", "en": "b"}},
    )
    assert renamed.status_code == 200
    assert renamed.json()["id"] == "cotizacion-premium"
    assert client.get("/api/templates/otra-cosa").status_code == 404


def test_delete_saved_template_and_builtin_protection(client):
    assert _create(client).status_code == 201
    assert client.delete("/api/templates/cotizacion-premium").status_code == 200
    assert client.delete("/api/templates/cotizacion-premium").status_code == 404

    session = client.post("/api/sessions", json={"input_text": SAMPLE, "template_id": "cotizacion-premium"})
    assert session.status_code == 400
    assert "Template not found" in session.json()["detail"]

    assert client.delete("/api/templates/landing-page").status_code == 400
    assert client.delete("/api/templates/does-not-exist").status_code == 404


def test_lite_mode_can_create_and_use_saved_templates(client):
    _set_mode(client, "lite")

    created = _create(client)
    assert created.status_code == 201
    assert any(
        template["id"] == "cotizacion-premium" and template["source"] == "saved"
        for template in client.get("/api/templates").json()
    )

    session = client.post("/api/sessions", json={"input_text": SAMPLE, "template_id": "cotizacion-premium"})
    assert session.status_code == 200
    assert "Enfoque: Cotizacion premium." in session.json()["draft"]["body"]