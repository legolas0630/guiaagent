"""Tests for scriptable CLI commands: sessions list/export, clients list, and analytics."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app
from guiaagent.cli import main


@pytest.fixture()
def populated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        c = test_client.post(
            "/api/clients",
            json={"name": "Mateo Vega", "company": "Estudio Andino", "currency": "MXN"},
        ).json()
        s1 = test_client.post(
            "/api/sessions",
            json={
                "input_text": "Necesito una landing page corporativa. Presupuesto $25,000 MXN.",
                "locale": "es",
                "client_id": c["id"],
            },
        ).json()
        test_client.post(f"/api/sessions/{s1['id']}/approve", json={"note": "OK"})
        s2 = test_client.post(
            "/api/sessions",
            json={"input_text": "Logo minimalista para cafetería.", "locale": "es"},
        ).json()
    return {"tmp_path": tmp_path, "client": c, "s1": s1, "s2": s2}


def test_cli_sessions_list_filters_and_json(populated_home, capsys):
    rc = main(["sessions", "list", "--status", "approved", "--json"])
    assert rc == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["id"] for row in rows] == [populated_home["s1"]["id"]]

    rc = main(["sessions", "list", "--client-id", populated_home["client"]["id"], "--json"])
    assert rc == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["id"] for row in rows] == [populated_home["s1"]["id"]]

    rc = main(["sessions", "list", "--search", "cafetería", "--json"])
    assert rc == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["id"] for row in rows] == [populated_home["s2"]["id"]]


def test_cli_sessions_export_formats_and_out_file(populated_home, capsys):
    sid = populated_home["s1"]["id"]

    # Markdown to stdout
    rc = main(["sessions", "export", sid, "--format", "md"])
    assert rc == 0
    md_out = capsys.readouterr().out
    assert "Propuesta" in md_out or "landing" in md_out.lower()

    # HTML to file
    html_file = populated_home["tmp_path"] / "proposal.html"
    rc = main(["sessions", "export", sid, "--format", "html", "--out", str(html_file)])
    assert rc == 0
    assert "Exported to" in capsys.readouterr().out
    html_text = html_file.read_text(encoding="utf-8")
    assert "@media print" in html_text
    assert "Mateo Vega" in html_text

    # JSON to stdout
    rc = main(["sessions", "export", sid, "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["session"]["id"] == sid

    # Missing session -> non-zero
    assert main(["sessions", "export", "missing-id"]) == 1


def test_cli_clients_list_and_analytics(populated_home, capsys):
    rc = main(["clients", "list", "--search", "Andino", "--json"])
    assert rc == 0
    clients = json.loads(capsys.readouterr().out)
    assert len(clients) == 1
    assert clients[0]["name"] == "Mateo Vega"
    assert clients[0]["session_count"] == 1

    rc = main(["analytics", "--json"])
    assert rc == 0
    analytics = json.loads(capsys.readouterr().out)
    assert analytics["sessions"]["total"] == 2
    assert analytics["sessions"]["approved"] == 1
    assert analytics["pipeline_by_currency"]["MXN"] == 25000
    assert analytics["counts"]["clients"] == 1
