"""Tests for workspace health diagnostics (doctor) and formula-safe CSV exports."""

from __future__ import annotations

import csv
import io
import json

from fastapi.testclient import TestClient
import pytest

from guiaagent.api import app
from guiaagent.cli import main


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("GUIAAGENT_HOME", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_diagnostics_endpoint_and_doctor_cli(client, capsys):
    res = client.get("/api/diagnostics")
    assert res.status_code == 200
    data = res.json()
    assert data["ok"] is True
    ids = {item["id"] for item in data["checks"]}
    assert {"sqlite_integrity", "data_dir_writable", "schema_tables", "web_assets"} <= ids
    assert all(item["status"] == "ok" for item in data["checks"])
    assert data["summary"]["db_size_bytes"] > 0

    rc = main(["doctor", "--json"])
    assert rc == 0
    cli_report = json.loads(capsys.readouterr().out)
    assert cli_report["ok"] is True


def test_sessions_and_clients_csv_exports_and_formula_safety(client, tmp_path):
    c = client.post(
        "/api/clients",
        json={"name": "=CMD|'/C calc'!A0", "company": "Estudio MX", "currency": "MXN"},
    ).json()
    s = client.post(
        "/api/sessions",
        json={
            "input_text": "Necesito una tienda en línea. Presupuesto $50,000 MXN.",
            "locale": "es",
            "client_id": c["id"],
        },
    ).json()
    client.patch(
        f"/api/sessions/{s['id']}",
        json={"title": "=SUM(A1:A2)", "tags": ["ecommerce"], "pinned": True},
    )
    client.post(
        f"/api/sessions/{s['id']}/time-entries",
        json={"description": "Arquitectura", "minutes": 90, "billable": True},
    )

    sessions_csv = client.get("/api/sessions/export.csv")
    assert sessions_csv.status_code == 200
    assert "text/csv" in sessions_csv.headers["content-type"]
    rows = list(csv.DictReader(io.StringIO(sessions_csv.text)))
    assert len(rows) == 1
    assert rows[0]["title"].startswith("'=SUM")
    assert rows[0]["client"].startswith("'=CMD")
    assert rows[0]["hours_logged"] == "1.5"
    assert rows[0]["tags"] == "ecommerce"
    assert rows[0]["pinned"] == "true"

    clients_csv = client.get("/api/clients/export.csv")
    assert clients_csv.status_code == 200
    c_rows = list(csv.DictReader(io.StringIO(clients_csv.text)))
    assert len(c_rows) == 1
    assert c_rows[0]["name"].startswith("'=CMD")
    assert c_rows[0]["session_count"] == "1"

    out_file = tmp_path / "sessions.csv"
    rc = main(["export-csv", "--target", "sessions", "--out", str(out_file)])
    assert rc == 0
    assert "ecommerce" in out_file.read_text(encoding="utf-8")
