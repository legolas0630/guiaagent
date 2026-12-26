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