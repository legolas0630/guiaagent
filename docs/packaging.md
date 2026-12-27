# Packaging and desktop-wrapper notes

GuiaAgent is a local-first web harness: a FastAPI server plus static HTML/JS.
The same tree can run from source, from a wheel, or inside a desktop shell.

## Requirements

- Python 3.11+
- `uv` (preferred) or `pip`
- A modern browser for the web UI
- No API key is required for demo/mock mode

## Run from source

```bash
cd guiaagent
uv sync
uv run guiaagent serve          # full mode, opens http://127.0.0.1:8765/
uv run guiaagent-lite           # lite mode, opens http://127.0.0.1:8765/lite.html
```

`guiaagent serve --lite` also works and opens `/lite.html`.

## Install the wheel

Build:

```bash
uv build
```

Install into a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install dist/guiaagent-0.1.0-py3-none-any.whl
guiaagent serve
guiaagent-lite
```

The wheel includes `guiaagent/web/`, so the server works from an installed
package without a source checkout. Verify by running from a directory that does
not contain the source tree:

```bash
cd /tmp
guiaagent serve --no-browser --port 8765
# open http://127.0.0.1:8765/lite.html
```

The packaging test builds a real wheel, installs it into a fresh venv, serves
both `/`, `/lite.html`, and runs `guiaagent selftest`.

## Windows launchers

- `start.bat` — full mode; `start.bat lite` starts Lite mode.
- `start-lite.bat` — dedicated Lite launcher.

They prefer `uv run`, fall back to an installed `guiaagent`/`guiaagent-lite`
command, and print install instructions instead of failing silently.

Linux/macOS launchers: `./start.sh` for full mode and `./start-lite.sh` for
Lite. They use `uv` when available, then an installed command, and pass through
serve flags (`./start.sh --profile agents --port 8765`).

## Desktop wrapper notes

GuiaAgent is deliberately shell-agnostic. A desktop app can host the existing
server and open the UI, rather than rewriting the workflow.

Recommended shape:

1. **Bundle the UI** with the app (the wheel already includes `web/`; a Tauri/
   Electron bundle can include the same static files).
2. **Start the server on loopback** on a fixed or dynamically allocated port.
   Do not expose it to the LAN; it is single-user and has no auth.
3. **Open the UI** after the server is healthy. `guiaagent-lite` opens
   `/lite.html`; full mode opens `/`.
4. **Handle lifecycle**: stop the server when the shell exits, show a clear
   port-in-use error, and optionally allow a user-chosen port.
5. **Data path**: set `GUIAAGENT_HOME` to an app-data directory so sessions,
   memories, templates, and agent runs live with the app.
6. **Secrets**: the API key uses the OS keyring (Windows Credential Manager,
   macOS Keychain, or Secret Service). Do not bake keys into the bundle.
- Offline: demo mode needs no network. Real providers need outbound HTTPS
  to the configured base URL.
- Distribution: code signing/notarization is still future work. There is
  no auto-updater or installer yet. A Tauri/Electron wrapper can add these
  without changing the harness logic.

## Profiles

`--profile lite|agents|full` (or Settings → Mode) selects capabilities:

- `lite`: core workflow only; agents/MCP/write audit return 403.
- `agents`: core plus agents, tool loops, write approvals, run history, audit.
- `full`: agents plus MCP management and MCP-backed tools.

The API and UI use the same profile. `--lite` remains a shorthand for `lite`.

Local models: loopback HTTP endpoints (`localhost`, `127.0.0.1`, `::1`) can be
used without an API key, so desktop builds can call Ollama/LM Studio-style local
servers. Remote endpoints still require a key. The settings UI has a local
preset and exposes `local_model` / `api_key_required`.

## Frozen builds

`packaging/guiaagent.spec` is a PyInstaller onedir entry point. Build on the
target OS (PyInstaller does not reliably cross-compile):

```bat
pyinstaller --noconfirm --clean packaging/guiaagent.spec
```

```bash
pyinstaller --noconfirm --clean packaging/guiaagent.spec
```

The spec bundles `web/` as `guiaagent/web` and includes the console entry point.
A Windows onedir build was smoke-tested locally with PyInstaller 6.22.3 /
Python 3.13: `--help` works, Lite serves `/`, `/lite.html`, and `/api/bootstrap`,
`/api/agents` returns 403 in Lite, and session create/draft works. Clean-machine,
Windows Defender/SmartScreen, Linux builds, code signing, and installers are
still unverified. Prefer onedir first; onefile starts slower and triggers more
antivirus friction.

## CI builds

`.github/workflows/build.yml` builds Windows and Ubuntu on-demand or on `v*`
tags, runs the exe/binary `--help` smoke test, and uploads the onedir folder as
an artifact. The Linux job also runs `scripts/smoke-linux.sh`, which starts the
Linux binary, checks the agents profile and MCP 403 gate, and creates a session
with a draft; it uploads a tarball that preserves the executable bit. A test run
passed on Ubuntu (`Linux smoke OK: agents profile, MCP blocked, session/draft
ready`).

### Minimal Tauri/Electron sketch

- Main process: spawn `guiaagent serve --no-browser --port <port>` with
  `GUIAAGENT_HOME` set to app data.
- Wait for `/api/health` to return `{"status":"ok",...}`.
- Open `http://127.0.0.1:<port>/lite.html` or `/` in the app webview/system
  browser.
- Kill the child process on window close; restart on next launch.
- Keep the server binary/CLI and the web assets version-matched.

## Known limits

- No desktop shell, installer, code signing, or auto-updater yet.
- Single-user local deployment; no authentication or multi-team sharing.
- The server is plain HTTP on loopback; use a reverse proxy/TLS only if you
  intentionally expose it, and add auth first.