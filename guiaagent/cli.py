"""Command line entry point for GuiaAgent."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import threading
import webbrowser
from pathlib import Path

import uvicorn

from . import db
from .api import app
from .config import load_settings, public_settings, save_settings
from .evals import run_evals
from .features import VALID_PROFILES
from .workflow import run_workflow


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
            f"{report['passed']}/{report['total']} extraction/draft fixtures passed in demo mode."
        )
    return 0 if report["failed"] == 0 else 1


def _config(_: argparse.Namespace) -> None:
    print(json.dumps(public_settings(load_settings()), ensure_ascii=False, indent=2))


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
    run.add_argument("--locale", default="es", choices=["es", "en"])
    run.set_defaults(func=_run)

    test = sub.add_parser("selftest", help="Run the mock workflow end to end.")
    test.set_defaults(func=_selftest)

    evals = sub.add_parser(
        "evals",
        help="Run extraction/draft fixtures in demo mode (no key, no network).",
    )
    evals.add_argument("--json", action="store_true", help="Print a machine-readable report.")
    evals.set_defaults(func=_evals)

    config = sub.add_parser("config", help="Show sanitized local settings.")
    config.set_defaults(func=_config)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    raise SystemExit(args.func(args) or 0)


if __name__ == "__main__":
    main()