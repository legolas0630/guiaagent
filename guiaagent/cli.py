"""Command line entry point for GuiaAgent."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path

import uvicorn

from . import db
from .api import app
from .config import load_settings, public_settings, save_settings
from .diagnostics import export_clients_csv, export_sessions_csv, run_diagnostics
from .evals import run_agent_evals, run_evals
from .features import VALID_PROFILES
from .provider_check import run_provider_check
from .workflow import render_proposal_html, run_workflow


def _serve(args: argparse.Namespace, *, lite: bool = False) -> None:
    if lite or getattr(args, "profile", None):
        settings = load_settings()
        settings.mode = "lite" if lite else args.profile
        save_settings(settings)
    host = args.host
    port = args.port
    url = f"http://{host}:{port}/lite.html" if lite else f"http://{host}:{port}"
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print(f"GuiaAgent is running at {url}")
    print("Press Ctrl+C to stop.")
    uvicorn.run(app, host=host, port=port, log_level="info")


def _serve_lite(args: argparse.Namespace) -> None:
    settings = load_settings()
    settings.mode = "lite"
    save_settings(settings)
    print("Lite mode enabled: agents and MCP are hidden.")
    _serve(args, lite=True)


def main_lite() -> None:
    parser = argparse.ArgumentParser(prog="guiaagent-lite")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    _serve_lite(parser.parse_args())


def _run(args: argparse.Namespace) -> None:
    settings = load_settings()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        old_home = os.environ.get("GUIAAGENT_HOME")
        os.environ["GUIAAGENT_HOME"] = tmp
        try:
            db.init_db()
            session = db.create_session(args.prompt, args.locale)
            result = run_workflow(settings, session["id"], args.prompt, args.locale)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        finally:
            if old_home is None:
                os.environ.pop("GUIAAGENT_HOME", None)
            else:
                os.environ["GUIAAGENT_HOME"] = old_home


def _selftest(_: argparse.Namespace) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        old_home = os.environ.get("GUIAAGENT_HOME")
        os.environ["GUIAAGENT_HOME"] = tmp
        try:
            db.init_db()
            settings = load_settings()
            settings.mock = True
            session = db.create_session("Necesito una landing page para mi estudio.", "es")
            result = run_workflow(settings, session["id"], session["input_text"], "es")
            assert result and result.get("extraction") and result.get("draft")
            print("selftest OK: extraction, draft, and persistence work in demo mode.")
        finally:
            if old_home is None:
                os.environ.pop("GUIAAGENT_HOME", None)
            else:
                os.environ["GUIAAGENT_HOME"] = old_home


def _evals(args: argparse.Namespace) -> int:
    suite = getattr(args, "suite", "workflow")
    if suite == "agents":
        report = run_agent_evals()
    elif suite == "all":
        wf = run_evals()
        ag = run_agent_evals()
        cases = wf["cases"] + ag["cases"]
        passed = wf["passed"] + ag["passed"]
        report = {
            "total": len(cases),
            "passed": passed,
            "failed": len(cases) - passed,
            "mode": "demo",
            "suite": "all",
            "cases": cases,
        }
    else:
        report = run_evals()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for case in report["cases"]:
            print(f"[{'ok' if case['status'] == 'pass' else 'FAIL'}] {case['id']}")
            for failure in case["failures"]:
                print(f"  - {failure}")
        print("")
        print(
            f"{report['passed']}/{report['total']} fixtures passed in demo mode (suite={suite})."
        )
    return 0 if report["failed"] == 0 else 1


def _config(_: argparse.Namespace) -> None:
    print(json.dumps(public_settings(load_settings()), ensure_ascii=False, indent=2))


def _check_provider(args: argparse.Namespace) -> int:
    settings = load_settings()
    if args.base_url:
        settings.base_url = args.base_url
    if args.model:
        settings.model = args.model
    settings.mock = False

    api_key: str | None = None
    if args.api_key_env:
        api_key = os.environ.get(args.api_key_env) or None
    elif os.environ.get("GUIAAGENT_API_KEY"):
        api_key = os.environ.get("GUIAAGENT_API_KEY")

    report = run_provider_check(
        settings,
        api_key=api_key,
        locale=args.locale,
        timeout=args.timeout,
        check_auth_error=not args.skip_auth_error,
        force_auth_error=args.force_auth_error,
        check_timeout=args.check_timeout,
        timeout_probe=args.timeout_probe,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report["checks"]:
            label = {"pass": "ok", "fail": "FAIL", "skipped": "skip"}[item["status"]]
            print(f"[{label}] {item['id']} ({item['duration_ms']}ms): {item['detail']}")
        print("")
        print(
            f"Provider check ({report['base_url']} · {report['model']}): "
            f"{report['passed']} passed, {report['failed']} failed, {report['skipped']} skipped."
        )
    return 0 if report["ok"] else 1


def _sessions_list(args: argparse.Namespace) -> int:
    db.init_db()
    rows = db.list_sessions(
        limit=args.limit,
        search=args.search,
        status=args.status,
        locale=args.locale,
        client_id=args.client_id,
    )
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        if not rows:
            print("No sessions found.")
        for row in rows:
            print(f"{row['id']}  [{row['status']}]  ({row['locale']})  {row['title']}")
    return 0


def _session_markdown(session: dict) -> str:
    extraction = session.get("extraction") or {}
    draft = session.get("draft") or {}
    lines = [
        f"# {draft.get('subject') or session.get('title') or 'Session'}",
        "",
        f"- ID: {session['id']}",
        f"- Status: {session.get('status', '')}",
        f"- Client: {extraction.get('client_name') or '—'}",
        f"- Project: {extraction.get('project') or '—'}",
        f"- Budget: {extraction.get('budget') or '—'}",
        f"- Deadline: {extraction.get('deadline') or '—'}",
        "",
        "## Draft",
        "",
        str(draft.get("body") or ""),
    ]
    return "\n".join(lines).strip() + "\n"


def _sessions_export(args: argparse.Namespace) -> int:
    db.init_db()
    session = db.get_session(args.session_id)
    if not session:
        print(f"Session not found: {args.session_id}", file=sys.stderr)
        return 1
    if args.format == "html":
        client_profile = (
            db.get_client(session["client_id"]) if session.get("client_id") else None
        )
        content = render_proposal_html(session, client_profile=client_profile)
    elif args.format == "json":
        payload = {
            "schema_version": 1,
            "session": session,
            "draft_revisions": db.list_draft_revisions(session["id"]),
        }
        content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    else:
        content = _session_markdown(session)

    if args.out:
        out_path = Path(args.out).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        print(f"Exported to {out_path}")
    else:
        sys.stdout.write(content)
    return 0


def _clients_list(args: argparse.Namespace) -> int:
    db.init_db()
    rows = db.list_clients(search=args.search)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        if not rows:
            print("No clients found.")
        for row in rows:
            company = f" ({row['company']})" if row.get("company") else ""
            print(
                f"{row['id']}  {row['name']}{company}  [{row['currency']}]  "
                f"sessions={row.get('session_count', 0)}"
            )
    return 0


def _analytics(args: argparse.Namespace) -> int:
    db.init_db()
    report = db.get_analytics()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["sessions"]
        print(
            f"Sessions: {s['total']} total "
            f"(approved={s['approved']}, ready={s['ready']}, "
            f"changes={s['changes_requested']}, approval_rate={s['approval_rate']}%)"
        )
        if report["pipeline_by_currency"]:
            parts = [
                f"{cur}: {val:,}" for cur, val in report["pipeline_by_currency"].items()
            ]
            print("Pipeline: " + ", ".join(parts))
        c = report["counts"]
        print(
            f"Clients: {c['clients']} · Memories: {c['memories']} · "
            f"Custom templates: {c['custom_templates']} · Agent runs: {c['agent_runs']}"
        )
    return 0


def _doctor(args: argparse.Namespace) -> int:
    report = run_diagnostics()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report["checks"]:
            print(f"[{'ok' if item['status'] == 'ok' else 'FAIL'}] {item['id']}: {item['detail']}")
        s = report["summary"]
        print(
            f"\nWorkspace: {s['data_dir']} · DB: {s['db_size_bytes']} bytes · "
            f"Profile: {s['profile']} · Sessions: {s['sessions']} · Clients: {s['clients']}"
        )
    return 0 if report["ok"] else 1


def _export_csv(args: argparse.Namespace) -> int:
    content = (
        export_clients_csv() if args.target == "clients" else export_sessions_csv()
    )
    if args.out:
        out_path = Path(args.out).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        print(f"Exported {args.target} CSV to {out_path}")
    else:
        sys.stdout.write(content)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="guiaagent", description="Guided agent harness.")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="Start the local web harness.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-browser", action="store_true")
    serve.add_argument("--lite", action="store_true", help="Start in barebones mode.")
    serve.add_argument(
        "--profile",
        choices=VALID_PROFILES,
        default=None,
        help="Start with a capability profile: lite, agents, or full.",
    )
    serve.set_defaults(func=lambda args: _serve_lite(args) if args.lite else _serve(args))

    run = sub.add_parser("run", help="Run one request in demo mode and print JSON.")
    run.add_argument("prompt")
    run.add_argument("--locale", default="es", choices=["es", "pt", "en"])
    run.set_defaults(func=_run)

    test = sub.add_parser("selftest", help="Run the mock workflow end to end.")
    test.set_defaults(func=_selftest)

    evals = sub.add_parser(
        "evals",
        help="Run extraction/draft and agent tool-loop fixtures in demo mode (no key, no network).",
    )
    evals.add_argument(
        "--suite",
        default="workflow",
        choices=["workflow", "agents", "all"],
        help="Which eval suite to run: workflow, agents, or all.",
    )
    evals.add_argument("--json", action="store_true", help="Print a machine-readable report.")
    evals.set_defaults(func=_evals)

    check = sub.add_parser(
        "check-provider",
        help="Run a live verification suite against an OpenAI-compatible provider.",
    )
    check.add_argument("--base-url", default=None, help="Override provider base URL.")
    check.add_argument("--model", default=None, help="Override provider model ID.")
    check.add_argument(
        "--api-key-env",
        default=None,
        help="Read the API key from this environment variable instead of the OS keyring.",
    )
    check.add_argument("--locale", default="es", choices=["es", "pt", "en"])
    check.add_argument("--timeout", type=float, default=None, help="Per-request timeout in seconds.")
    check.add_argument(
        "--skip-auth-error",
        action="store_true",
        help="Skip probing invalid-key 401/403 mapping.",
    )
    check.add_argument(
        "--force-auth-error",
        action="store_true",
        help="Run the invalid-key probe even on loopback URLs.",
    )
    check.add_argument(
        "--check-timeout",
        action="store_true",
        help="Probe timeout enforcement with --timeout-probe seconds.",
    )
    check.add_argument(
        "--timeout-probe",
        type=float,
        default=0.001,
        help="Timeout in seconds used when --check-timeout is enabled.",
    )
    check.add_argument("--json", action="store_true", help="Print a machine-readable report.")
    check.set_defaults(func=_check_provider)

    sessions_cmd = sub.add_parser("sessions", help="List or export local sessions.")
    sessions_sub = sessions_cmd.add_subparsers(dest="sessions_action", required=True)
    sessions_list = sessions_sub.add_parser("list", help="List saved sessions.")
    sessions_list.add_argument("--limit", type=int, default=50)
    sessions_list.add_argument("--status", default=None)
    sessions_list.add_argument("--search", default=None)
    sessions_list.add_argument("--locale", default=None)
    sessions_list.add_argument("--client-id", default=None)
    sessions_list.add_argument("--json", action="store_true")
    sessions_list.set_defaults(func=_sessions_list)

    sessions_export = sessions_sub.add_parser("export", help="Export a session as md, html, or json.")
    sessions_export.add_argument("session_id")
    sessions_export.add_argument("--format", default="md", choices=["md", "html", "json"])
    sessions_export.add_argument("--out", default=None)
    sessions_export.set_defaults(func=_sessions_export)

    clients_cmd = sub.add_parser("clients", help="Inspect local client profiles.")
    clients_sub = clients_cmd.add_subparsers(dest="clients_action", required=True)
    clients_list = clients_sub.add_parser("list", help="List saved clients.")
    clients_list.add_argument("--search", default=None)
    clients_list.add_argument("--json", action="store_true")
    clients_list.set_defaults(func=_clients_list)

    analytics_cmd = sub.add_parser("analytics", help="Show local pipeline analytics.")
    analytics_cmd.add_argument("--json", action="store_true")
    analytics_cmd.set_defaults(func=_analytics)

    doctor_cmd = sub.add_parser("doctor", help="Run local workspace health diagnostics.")
    doctor_cmd.add_argument("--json", action="store_true")
    doctor_cmd.set_defaults(func=_doctor)

    csv_cmd = sub.add_parser("export-csv", help="Export sessions or clients to spreadsheet-safe CSV.")
    csv_cmd.add_argument("--target", default="sessions", choices=["sessions", "clients"])
    csv_cmd.add_argument("--out", default=None)
    csv_cmd.set_defaults(func=_export_csv)

    config = sub.add_parser("config", help="Show sanitized local settings.")
    config.set_defaults(func=_config)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())