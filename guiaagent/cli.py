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
from .config import load_settings, public_settings
from .workflow import run_workflow


def _serve(args: argparse.Namespace) -> None:
    host = args.host
    port = args.port
    url = f"http://{host}:{port}"
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print(f"GuiaAgent is running at {url}")
    print("Press Ctrl+C to stop.")
    uvicorn.run(app, host=host, port=port, log_level="info")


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


def _config(_: argparse.Namespace) -> None:
    print(json.dumps(public_settings(load_settings()), ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="guiaagent", description="Guided agent harness.")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="Start the local web harness.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-browser", action="store_true")
    serve.set_defaults(func=_serve)

    run = sub.add_parser("run", help="Run one request in demo mode and print JSON.")
    run.add_argument("prompt")
    run.add_argument("--locale", default="es", choices=["es", "en"])
    run.set_defaults(func=_run)

    test = sub.add_parser("selftest", help="Run the mock workflow end to end.")
    test.set_defaults(func=_selftest)

    config = sub.add_parser("config", help="Show sanitized local settings.")
    config.set_defaults(func=_config)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()