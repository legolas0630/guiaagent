"""Checks for clean-machine smoke scripts, Windows installer spec, and CI build matrix."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_windows_smoke_script_covers_functional_flow():
    script = ROOT / "scripts" / "smoke-windows.ps1"
    assert script.is_file(), "scripts/smoke-windows.ps1 is missing"
    body = script.read_text(encoding="utf-8")
    for required in (
        "--profile",
        "agents",
        "/api/health",
        "/api/bootstrap",
        "/api/agents",
        "/api/mcp/servers",
        "403",
        "/api/sessions",
    ):
        assert required in body, f"{required} missing from scripts/smoke-windows.ps1"


def test_clean_linux_smoke_script_is_valid_shell_and_isolated():
    script = ROOT / "scripts" / "smoke-clean-linux.sh"
    assert script.is_file(), "scripts/smoke-clean-linux.sh is missing"
    body = script.read_text(encoding="utf-8")
    for required in (
        "tar -xzf",
        "GUIAAGENT_HOME",
        "/api/health",
        "/api/bootstrap",
        "/api/mcp/servers",
        "/api/sessions",
        "PATH=",
    ):
        assert required in body, f"{required} missing from scripts/smoke-clean-linux.sh"
    if shutil.which("bash"):
        check = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        assert check.returncode == 0, check.stderr


def test_inno_setup_spec_targets_onedir_bundle_and_per_user_install():
    iss = ROOT / "packaging" / "guiaagent.iss"
    assert iss.is_file(), "packaging/guiaagent.iss is missing"
    body = iss.read_text(encoding="utf-8")
    for required in (
        "GuiaAgent",
        "guiaagent.exe",
        "PrivilegesRequired=lowest",
        "dist-exe\\guiaagent\\*",
        "--lite",
    ):
        assert required in body, f"{required} missing from packaging/guiaagent.iss"


def test_ci_workflow_runs_windows_smoke_zip_and_clean_linux_container():
    workflow = ROOT / ".github" / "workflows" / "build.yml"
    body = workflow.read_text(encoding="utf-8")
    assert "scripts/smoke-windows.ps1" in body
    assert "guiaagent-windows-x86_64.zip" in body
    assert "scripts/smoke-clean-linux.sh" in body
    assert "ubuntu:24.04" in body


def test_electron_desktop_wrapper_files_and_node_tests():
    desktop = ROOT / "desktop"
    for rel in ("package.json", "main.js", "preload.js", "server.js", "test/server.test.js"):
        assert (desktop / rel).is_file(), f"desktop/{rel} is missing"
    main_js = (desktop / "main.js").read_text(encoding="utf-8")
    assert "contextIsolation: true" in main_js
    assert "nodeIntegration: false" in main_js
    assert "stopServer" in main_js

    if shutil.which("node"):
        for js_file in ("main.js", "preload.js", "server.js"):
            syntax = subprocess.run(
                ["node", "--check", str(desktop / js_file)],
                capture_output=True,
                text=True,
            )
            assert syntax.returncode == 0, syntax.stderr
        result = subprocess.run(
            ["node", "--test", str(desktop / "test" / "server.test.js")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stdout + result.stderr
