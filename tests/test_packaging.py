"""Packaging checks: the UI must ship inside the wheel and an installed wheel must run.

These build a real wheel/sdist and install it into a fresh virtual environment,
so they catch the "installed but the UI is missing" class of bug. They need
``uv`` (the project's build tool) and are skipped otherwise.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(
    shutil.which("uv") is None,
    reason="uv is required to build and install distributions",
)


def _run(args: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, **kwargs)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _venv_python(venv: Path) -> Path:
    candidate = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    assert candidate.is_file(), f"missing interpreter: {candidate}"
    return candidate


def _console_script(venv: Path, name: str = "guiaagent") -> Path:
    filename = f"{name}.exe" if os.name == "nt" else name
    candidate = venv / ("Scripts" if os.name == "nt" else "bin") / filename
    assert candidate.is_file(), f"missing console script: {candidate}"
    return candidate


@pytest.fixture(scope="session")
def built_wheel(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("dist")
    result = _run(["uv", "build", "--out-dir", str(out)])
    assert result.returncode == 0, result.stdout + result.stderr

    wheel = next(out.glob("*.whl"))
    sdist = next(out.glob("*.tar.gz"))

    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    for required in (
        "guiaagent/web/index.html",
        "guiaagent/web/app.js",
        "guiaagent/web/styles.css",
        "guiaagent/web/lite.html",
    ):
        assert required in names, f"{required} missing from the wheel"

    with tarfile.open(sdist) as archive:
        sdist_names = set(archive.getnames())
    assert any(name.endswith("/web/index.html") for name in sdist_names), (
        "web/index.html missing from the sdist; building from it would lose the UI"
    )
    return wheel


def test_installed_lite_launcher_serves_lite_ui(built_wheel: Path, tmp_path: Path) -> None:
    venv = tmp_path / "venv-lite"
    created = _run(["uv", "venv", "--seed", str(venv)])
    assert created.returncode == 0, created.stderr
    installed = _run([str(_venv_python(venv)), "-m", "pip", "install", str(built_wheel)])
    assert installed.returncode == 0, installed.stdout + installed.stderr

    home = tmp_path / "home-lite"
    env = os.environ.copy()
    env["GUIAAGENT_HOME"] = str(home)

    port = _free_port()
    process = subprocess.Popen(
        [str(_console_script(venv, "guiaagent-lite")), "--no-browser", "--port", str(port)],
        cwd=str(tmp_path),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        deadline = time.time() + 20
        settings = None
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/settings", timeout=1) as response:
                    settings = json.loads(response.read())
                break
            except OSError:
                if process.poll() is not None:
                    break
                time.sleep(0.25)

        assert settings is not None, "installed lite launcher did not start"
        assert settings["mode"] == "lite"

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/lite.html", timeout=2) as response:
            assert response.status == 200
            assert b"GuiaAgent Lite" in response.read()
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def test_installed_wheel_serves_the_ui(built_wheel: Path, tmp_path: Path) -> None:
    venv = tmp_path / "venv"
    created = _run(["uv", "venv", "--seed", str(venv)])
    assert created.returncode == 0, created.stderr
    python = _venv_python(venv)

    installed = _run([str(python), "-m", "pip", "install", str(built_wheel)])
    assert installed.returncode == 0, installed.stdout + installed.stderr

    home = tmp_path / "home"
    env = os.environ.copy()
    env["GUIAAGENT_HOME"] = str(home)

    port = _free_port()
    process = subprocess.Popen(
        [str(_console_script(venv)), "serve", "--no-browser", "--port", str(port)],
        cwd=str(tmp_path),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        body = None
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
                    body = response.read()
                break
            except OSError:
                if process.poll() is not None:
                    break
                time.sleep(0.25)

        assert body is not None, "installed server did not serve the UI"
        assert b"GuiaAgent" in body

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/lite.html", timeout=2) as response:
            assert response.status == 200

        selftest = _run([str(_console_script(venv)), "selftest"], env=env)
        assert selftest.returncode == 0, selftest.stdout + selftest.stderr
        assert "selftest OK" in selftest.stdout
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()