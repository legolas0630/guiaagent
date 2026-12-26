from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def _make_session(client, locale="es"):
    response = client.post(
        "/api/sessions",
        json={
            "input_text": (
                "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. "
                "Quiero publicarla para la semana del 15 de diciembre. "
                "Presupuesto aproximado de $40,000 MXN."
            ),
            "locale": locale,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_quote_options_create_and_store(client):
    session = _make_session(client)
    response = client.post(
        f"/api/sessions/{session['id']}/quote-options",
        json={"note": "Priorizar precio."},
    )
    assert response.status_code == 200
    options = response.json()["quote_options"]
    assert len(options["options"]) == 3
    assert [option["name"] for option in options["options"]] == [
        "Esencial",
        "Estándar",
        "Premium",
    ]
    assert options["recommendation"] == "Estándar"
    assert [option["investment"] for option in options["options"]] == [
        "$40,000 MXN",
        "$50,000 MXN",
        "$60,000 MXN",
    ]
    assert options["note"] == "Priorizar precio."

    loaded = client.get(f"/api/sessions/{session['id']}").json()
    assert loaded["quote_options"] == options


def test_quote_options_english_locale(client):
    session = _make_session(client, locale="en")
    response = client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    assert response.status_code == 200
    options = response.json()["quote_options"]
    assert [option["name"] for option in options["options"]] == [
        "Essential",
        "Standard",
        "Premium",
    ]


def test_quote_options_missing_session_is_404(client):
    assert client.post("/api/sessions/missing/quote-options", json={}).status_code == 404


def test_select_quote_option_and_export(client):
    session = _make_session(client)
    created = client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    assert created.status_code == 200
    response = client.post(
        f"/api/sessions/{session['id']}/quote-options/select",
        json={"index": 1},
    )
    assert response.status_code == 200
    selected = response.json()["selected_quote"]
    assert selected["name"] == "Estándar"

    exported = client.post(f"/api/sessions/{session['id']}/export")
    assert exported.status_code == 200
    content = exported.json()["content"]
    assert "## Opcion seleccionada" in content
    assert "Estándar" in content


def test_apply_quote_to_draft(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    response = client.post(
        f"/api/sessions/{session['id']}/quote-options/apply",
        json={"index": 1},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["selected_quote"]["name"] == "Estándar"
    assert "## Selected quote" in updated["draft"]["body"]
    assert "Estándar" in updated["draft"]["body"]

    again = client.post(
        f"/api/sessions/{session['id']}/quote-options/apply",
        json={"index": 1},
    )
    assert again.status_code == 200
    assert again.json()["draft"]["body"].count("## Selected quote") == 1


def test_apply_invalid_quote_option_is_400(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    response = client.post(
        f"/api/sessions/{session['id']}/quote-options/apply",
        json={"index": 99},
    )
    assert response.status_code == 400


def test_select_invalid_quote_option_is_400(client):
    session = _make_session(client)
    client.post(f"/api/sessions/{session['id']}/quote-options", json={})
    response = client.post(
        f"/api/sessions/{session['id']}/quote-options/select",
        json={"index": 99},
    )
    assert response.status_code == 400