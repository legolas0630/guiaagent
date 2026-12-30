# GuiaAgent

**Guided work, without the learning curve.**

GuiaAgent is a local agent harness for freelancers and small teams in Latin
America. It turns a pasted client request into a structured brief and a draft
email, then keeps the draft in a review state where a human decides what happens
next. Nothing is sent automatically.

This is the first harness slice, not a wrapper around someone else's agent
platform. The loop, tool boundary, approvals, persistence, and provider
adapter are the product.

## Quick start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
cd guiaagent
uv sync
uv run guiaagent serve
```

Lite/barebones: `uv run guiaagent-lite` (opens `/lite.html`), or
`uv run guiaagent serve --lite`. Windows: `start-lite.bat` for the standalone
quick-start page; `start.bat lite` also works. The full harness opens
`http://127.0.0.1:8765/`.

Profiles: Lite/Core is the guided workflow without agents/MCP; Agents adds
custom agents, tool loops, write approvals, run history, and the write audit;
Full adds MCP servers. Choose one in **Settings → Mode** or start with
`guiaagent serve --profile agents` (`lite`, `agents`, or `full`). The API and
UI use the same profile, so a disabled feature is not merely hidden.

Local models work with loopback OpenAI-compatible servers. For Ollama, use a
base URL like `http://127.0.0.1:11434/v1` and leave the API key blank; the
**Local preset (Ollama)** button fills the URL and unchecks demo mode. LM Studio
or another server may use a different port, so edit the URL/model. Only
loopback HTTP endpoints are keyless; remote endpoints still require a key.

Open the URL it prints (usually `http://127.0.0.1:8765`).

The app starts in **Demo mode**: it uses deterministic mock extraction and draft
generation so you can try the full flow without an API key. When you want a real
model, open **Settings**, choose an OpenAI-compatible provider, enter the base
URL and model, and add your API key. The key is stored in the OS keyring, not in
the repo or in the database.

```bash
uv sync --extra dev
uv run guiaagent selftest
uv run guiaagent evals --suite all
uv run guiaagent run "Necesito una landing page para mi estudio."
uv run guiaagent sessions list --json
uv run guiaagent clients list
uv run guiaagent analytics
uv run guiaagent doctor
uv run guiaagent export-csv --target sessions --out sessions.csv
uv run --extra dev pytest -q
```

To verify a real OpenAI-compatible endpoint end to end (extraction, draft, tool call, auth error, and optional timeout):

```bash
GUIAAGENT_API_KEY="sk-..." uv run guiaagent check-provider --base-url https://api.openai.com/v1 --model gpt-4o-mini --check-timeout
```

## Packaging and Windows

The web UI is bundled inside the wheel, so an installed package works without
a source checkout:

```bat
uv build
pip install dist\guiaagent-0.1.0-py3-none-any.whl
guiaagent serve
```

`start.bat` is the Windows launcher: it uses `uv run` when uv is available and
falls back to an installed `guiaagent` command, and `start.bat lite` starts the
barebones workflow. `start-lite.bat` is a dedicated Lite launcher, and
`guiaagent-lite` is the matching console command; both open `/lite.html`. If
neither is present it prints the install step instead of failing silently. The
launcher also refuses to run when `web\index.html` is missing, rather than
starting a server with no interface.

See [docs/packaging.md](docs/packaging.md) for wheel/venv checks, portable data
paths, Windows Inno Setup (`packaging/guiaagent.iss`), and desktop wrapper notes.

Data stays local: `%USERPROFILE%\.guiaagent` by default, or a portable folder
when `GUIAAGENT_HOME` is set. The console entry point is `guiaagent`; the server
binds to `127.0.0.1:8765` and opens the default browser
(`--no-browser` to suppress that, `--port` to change).

Desktop wrapper (`desktop/`): an Electron shell wraps the local loopback server
without changing the web contract — `desktop/server.js` allocates a free
loopback port, sets `GUIAAGENT_HOME` to OS app data, waits for `/api/health`,
opens `/` or `/lite.html` in a sandboxed window, and stops the child process on
quit. Run `node --test desktop/test/server.test.js` to test the lifecycle
against the local backend.

## What it does

1. **Capture** — paste a brief, email, or message. The harness stores the raw
   input and a session.
2. **Extract** — identify the project, deliverables, requirements, deadline,
   budget, tone, and missing information. Missing values are marked, not
   invented.
3. **Draft** — produce a short, professional proposal email with next steps.
4. **Review** — edit the draft in place. Saving updates the session; approving
   records an optional note and timestamp, and requesting changes records a
   note and timestamp and returns the draft for another round. Exporting a
   Markdown file includes the approval or changes section; a separate JSON
   export includes the session, revisions, and activity, and Import JSON can
   restore that backup as a new session or, with the replace checkbox, replace
   the existing session with the same ID. Export all / Import all handle a
   multi-session bundle, and the same replace option restores bundle sessions
   by ID when a session already exists. Export all also includes custom
   templates and memories; Import all restores missing ones and updates them
   when replace is on. Duplicate creates a new “Copy of ...” session with the
   current draft, revisions, quote options, follow-up, and memories, ready for
   editing. Rename changes only the title and leaves unsaved draft edits alone.
   The session timeline
   records the intake, extraction, draft, price options, follow-up, changes,
   and approval events with timestamps. Previous drafts are kept as revisions
   and can be restored. You can compare any revision with the current draft
   before restoring it.
5. **Remember** — sessions and memories are stored locally. The v1 app keeps a
   simple memory table for future workflow extensions.
6. **Follow up** — from a reviewed session, create a follow-up email with an
   optional note, then save or copy it.
7. **Price options** — generate three tiers (essential/standard/premium) with
   scope, investment, timeline, and next steps. Select one, apply it to the draft
   (with replace-safe markers), and exports include the chosen option.

The harness is deliberately read-only in the UI. There are no email, WhatsApp,
CRM, payment, or calendar actions in v1. That is the approval boundary: side
effects are gated, visible, and human-driven.

## Agents, MCP, and Lite

The harness ships with 25 presets, including Orchestrator, Implementation
Engineer, Quality Reviewer, QA Agent, Security Agent, UI Agent, Product/UX,
Research Analyst, Data Agent, Docs Agent, Localization Agent, Performance
Agent, Release Ops, Admin Agent, API Integrations, User Dashboard, Debugger,
and project-specific agents for Aztli, CarlosCrucesMusic, CualliMovil,
InstaCarrito, Más Amor, Taquería Los Pastorcitos, and XiwaMe. Open **Agents** to
run one or create a custom agent with a system prompt, model, tools, and MCP
servers.

Agent runs use a real tool loop: the model can request tools, the harness
executes them under the workspace boundary, and the transcript and tool calls
are persisted. File writes return a unified before/after diff, and the run
detail shows Created/Updated paths with that diff. Writes are staged with a
per-file diff and require approve/reject before touching the workspace. Past
runs are kept per agent, show step/tool counts, and can be reopened with a full
step-level audit. The Agents page also has a Write decisions audit that lists
every resolved write with its timestamp, tool, path, run, result/error, and
decision, so approval history is visible after the run closes. Rejecting a
write accepts an optional reason that is stored with the decision. The run
modal also downloads a Markdown transcript/report with the full step log.

MCP support includes local stdio servers and HTTP MCP endpoints. Add and test a
server on the Agents page, then attach it to an agent. The client initializes,
lists tools, and calls tools over the MCP protocol.

**Agent import/export.** The Agents page can export all custom agents as one JSON
bundle (`/api/agents/export`) or a single agent (`/api/agents/{id}/export`), and
import either a bundle or a single agent (`/api/agents/import`). Exports contain
only portable fields — name, slug, description, system prompt, model, tools, and
MCP server IDs — and presets are not included because they ship with the app.
Every imported tool ID must exist in the built-in registry and every MCP server
ID must already exist; invalid entries are rejected with a specific message
instead of being saved and failing at run time. Import with `overwrite: true` to
update an agent that shares a slug; without it a duplicate slug is an error.

**Lite mode** is the barebones path: `uv run guiaagent serve --lite` starts with
agents and MCP hidden and the API rejecting agent/MCP management. It is aimed at
users who want the core guided workflow with less machinery. The standalone page
at `/lite.html` adds a short "How it works" quick start and keeps only the
template picker; the main page hides the agent selector when the server is in
Lite mode. Memories and templates work in both modes. Full mode is the default
and is where agents, tool loops, and MCP live.

## Templates and memory

Templates are reusable starting points for common work: landing page,
automation, brand site, app, research, and content/copy. Pick one on the
Workflow page; it adds a style addendum to the extraction/draft prompt and is
shown in the result so the choice is visible. You can also save your own
templates from the Workflow page's **Plantillas** panel; built-ins stay
read-only, saved templates can be edited or deleted, and IDs are normalized.

Memories are key/value context stored locally. Add them in the Memory panel and
they are included in the workflow prompt (and echoed in the demo draft), so
repeated preferences such as tone, currency, or client details do not have to
be retyped. Updating a memory keeps its previous values in a history; open
**Historial** to restore an older version. Sessions show which memories were
used. Memories and templates work in both Full and Lite modes.

## Architecture

```text
Browser (vanilla JS)
      |
      |  JSON / same origin
      |
FastAPI API
  |-- config: base URL, model, mock flag, keyring credential
  |-- SQLite: sessions, messages, extraction, draft, memories, tool/approval audit
  |-- workflow: extract -> draft -> persist
  |-- LLM: OpenAI-compatible chat completions, JSON output via strict prompt
  |-- tools: read-only workspace tools; writes require approval
```

- `guiaagent/workflow.py` owns the two-step product workflow.
- `guiaagent/llm.py` owns provider retries/errors and JSON parsing.
- `guiaagent/db.py` owns the local durable record.
- `guiaagent/tools.py` is the future tool boundary; the model never gets to call
  it directly.
- `web/` is the desktop-first interface. A Tauri or Electron shell can wrap it
  later without changing the API.

## Data and safety

- Everything runs locally. The database defaults to
  `~/.guiaagent/guiaagent.db`.
- Settings live in `~/.guiaagent/config.json`; API keys live in the OS keyring.
- `GUIAAGENT_HOME` can override the local home (useful for tests and portable
  installs).
- Demo mode uses no network calls.
- Live mode calls the configured provider with the pasted text. Review your data
  retention and provider terms before sending sensitive material.
- The app does not send email, create invoices, or modify production systems.
  Those would require explicit approvals and a clear audit trail.

## Roadmap

- Tauri/Electron desktop shell that wraps the packaged wheel (auto-updates still to come).
- More workflows: scoping, quote comparison, follow-up sequences, project notes.
- Memory for clients and preferences, with editable recall.
- Approval-gated file/shell tools with diffs and audit logs.
- Eval fixtures and regression suites for extraction quality and drafting tone.
- Spanish-first tuning, then Portuguese/English expansions.
- A real desktop shell with offline mode and local model support.

## Docs and changelog

- [CHANGELOG.md](CHANGELOG.md) — what changed, grouped by milestone.
- [docs/status.md](docs/status.md) — current snapshot, how to verify it, known gaps.
- [docs/roadmap.md](docs/roadmap.md) — roadmap by horizon and a milestone ledger.

## License

MIT. See `LICENSE`.