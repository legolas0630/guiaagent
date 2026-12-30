import json

import pytest

from guiaagent.cli import build_parser
from guiaagent.config import Settings
from guiaagent.evals import AGENT_FIXTURES, FIXTURES, Fixture, run_agent_evals, run_evals


def test_evals_pass_in_demo_mode():
    report = run_evals()
    assert report["mode"] == "demo"
    assert report["total"] == len(FIXTURES) >= 20
    assert report["failed"] == 0
    assert all(case["status"] == "pass" for case in report["cases"])
    ids = {case["id"] for case in report["cases"]}
    assert {"pt-landing-known", "pt-app-missing", "es-cop-fin-de-mes", "es-pen-proxima-semana"} <= ids


def test_agent_evals_pass_in_demo_mode():
    report = run_agent_evals()
    assert report["mode"] == "demo"
    assert report["total"] == len(AGENT_FIXTURES) >= 4
    assert report["failed"] == 0
    assert all(case["status"] == "pass" for case in report["cases"])
    ids = {case["id"] for case in report["cases"]}
    assert {
        "agent-read-file",
        "agent-list-files",
        "agent-traversal-blocked",
        "agent-write-approval",
    } <= ids


def test_evals_require_demo_mode():
    with pytest.raises(ValueError, match="demo mode"):
        run_evals(settings=Settings(mock=False))


def test_evals_detect_mismatched_fixture():
    bad = Fixture(
        id="wrong-budget",
        locale="es",
        prompt="Quiero una página web para un café. Presupuesto: $10,000 MXN.",
        budget="$99,000 MXN",
        missing=("fecha límite",),
        draft_contains=("$99,000 MXN",),
    )
    report = run_evals([bad])
    assert report["total"] == 1
    assert report["passed"] == 0
    assert report["failed"] == 1
    failures = " ".join(report["cases"][0]["failures"])
    assert "budget.value" in failures
    assert "draft.contains" in failures


def test_evals_cli_json(capsys):
    args = build_parser().parse_args(["evals", "--json"])
    assert args.func(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "demo"
    assert payload["failed"] == 0
    assert payload["total"] == len(FIXTURES)
    assert {case["id"] for case in payload["cases"]} == {fixture.id for fixture in FIXTURES}


def test_evals_cli_suite_all_includes_agent_evals(capsys):
    args = build_parser().parse_args(["evals", "--suite", "all", "--json"])
    assert args.func(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["failed"] == 0
    assert payload["total"] == len(FIXTURES) + len(AGENT_FIXTURES)