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
7. **Offline**: demo mode needs no network. Real providers need outbound HTTPS
   to the configured base URL.
8. **Distribution**: code signing/notarization is still future work. There is
   no auto-updater or installer yet. A Tauri/Electron wrapper can add these
   without changing the harness logic.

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