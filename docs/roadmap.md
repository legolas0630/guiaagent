# Roadmap

GuiaAgent is a local-first harness: a pasted request becomes a brief and a
draft, and a human decides what happens next. The roadmap follows that shape —
first make the core trustworthy, then widen who can use it, then add desktop
and quality tooling.

## Now (v0.1.x)

- [x] Guided workflow with review/approval and Markdown export.
- [x] Demo mode that runs with no key and no network.
- [x] Custom agents, a real tool loop, and approval-gated writes.
- [x] Agent JSON import/export with tool/MCP ID validation.
- [x] Templates and local memory.
- [x] Per-agent run history.
- [x] Lite mode plus a standalone quick-start page.
- [x] Wheel packaging that includes the web UI and a Windows launcher.
- [x] Keyboard/responsive accessibility pass plus focus management and live
  regions, with regression tests and headless browser checks.
- [x] Docs: changelog, status snapshot, and this roadmap (milestone 6).
- [x] Extraction/draft evals: 16 fixtures runnable in demo mode (milestone 7).
- [x] Workflow context files: bounded read-only workspace inputs for intake and
  drafting, with per-file and per-run caps, traversal blocking, and per-file
  reporting for missing paths.
- [x] Real-provider adapter exercised end to end against a local
  OpenAI-compatible mock (HTTP path, auth/model passthrough, 500 mapping,
  invalid-JSON retry, empty content, and one clear 502 when invalid JSON
  repeats; a hung provider is cut off by a named 90s timeout, not retried);
  a live external endpoint remains a manual check.
- [x] Memory versions/correction: updates archive the prior value, history is
  readable and restorable, and sessions record which memories were used.
- [x] Follow-up drafts: create a follow-up from a reviewed session with an
  optional note, save the result, and copy it.
- [x] Quote options: generate three tiers with scope, scaled investment,
  timeline, and next steps, stored on the session.
- [x] Capability profiles: Lite/Core, Agents, and Full gate agent/MCP/audit
  capabilities in the API and UI, with `/api/bootstrap` and CLI/profile
  switching.
- [x] PyInstaller onedir packaging skeleton with a Windows smoke test; Linux
  and installer/signing work remains.

## Next (v0.2)

1. **Live-provider check.** Scripted CLI (`guiaagent check-provider`) now runs
   extraction, drafting, tool-calling roundtrip, invalid-key error mapping, and
   optional timeout probes against any OpenAI-compatible endpoint (covered
   offline by `tests/test_provider_check.py`). A manual run against a real
   external endpoint with a live key remains the final operator check.
2. **Better approval UX.** Done: per-file diff preview with color-coded unified
   diffs, single and batch approve/reject (`approve-all` / `reject-all`) with
   rejection reasons, and a filterable write-decisions audit view with summary
   counts and filtered JSON export.
3. **More workflows.** Done: built-in **Scoping** (`scoping`) and **Project
   notes** (`project-notes`) templates with structured drafts, 3-step
   **Follow-up sequences** (`POST /api/sessions/{id}/followup-sequence`) with
   duplicate/backup/Markdown export support, and **Quote comparison**
   (`GET /api/sessions/{id}/quote-comparison` plus side-by-side table in UI).

## Later (v0.3+)

- Electron desktop shell (`desktop/`) around the packaged server/wheel is
  implemented with loopback lifecycle management and Node integration tests;
  signed/notarized installers and auto-updates remain future work.
- Spanish-first LatAm tuning (MXN/COP/ARS/CLP/PEN/BRL + LatAm deadlines) and
  Portuguese (`pt`) + English (`en`) full-stack support shipped.
- Local model support and offline mode for the core workflow (loopback keyless
  OpenAI-compatible models already shipped).
- Optional team hosting with authentication, if the local-first model stops
  fitting the users it was built for.

## Non-goals for now

- Automatic sending of email, WhatsApp, invoices, or CRM updates. Side effects
  stay gated, visible, and human-driven.
- Replacing a general agent platform. The loop, tool boundary, approvals, and
  persistence are the product; no wrapper around someone else's runtime.
- Real-time collaboration or shared workspaces in the local version.

## Milestone ledger

| # | Milestone | State | Primary files |
| --- | --- | --- | --- |
| 1 | Agent import/export JSON with tool/MCP ID validation, UI wiring | Done | `guiaagent/agents.py`, `web/agents.js`, `tests/test_agents_import_export.py` |
| 2 | Workflow tool loop, memory, and saved templates while keeping demo deterministic | Done | `guiaagent/workflow.py`, `templates.py`, `tests/test_templates_memory.py` |
| 3 | Lite mode polish: standalone page, quick start, hidden agent/MCP UI | Done | `web/lite.html`, `web/app.js`, `tests/test_lite_mode.py` |
| 4 | Packaging and Windows: wheel bundling, `start.bat`, launch checks | Done | `pyproject.toml`, `start.bat`, `tests/test_packaging.py` |
| 5 | UI accessibility/responsive pass on workflow and agents pages, including focus return and live regions | Done | `web/modal.js`, `web/app.js`, `web/index.html`, `web/lite.html`, `web/agents.js`, `web/styles.css`, `tests/test_web_ui.py` |
| 6 | Docs/roadmap/status and a concise CHANGELOG | Done | `CHANGELOG.md`, `docs/status.md`, `docs/roadmap.md` |
| 7 | Extraction/draft eval fixtures runnable in demo mode, with demo fixes they exposed | Done | `guiaagent/evals.py`, `guiaagent/workflow.py`, `guiaagent/cli.py`, `tests/test_evals.py` |
| 8 | Capability profiles (Lite/Core, Agents, Full), `/api/bootstrap`, Linux launchers, and a PyInstaller onedir skeleton | Done, with Windows & Linux CI smoke tests | `guiaagent/features.py`, `guiaagent/api.py`, `guiaagent/cli.py`, `packaging/guiaagent.spec`, `start.sh`, `start-lite.sh`, `tests/test_profiles.py` |
| 9 | Scripted live-provider check CLI, clean-machine CI + Windows smoke/installer spec, batch approval UX + audit filters, scoping/project-notes/follow-up-sequence/quote-comparison workflows | Done | `guiaagent/provider_check.py`, `scripts/smoke-windows.ps1`, `scripts/smoke-clean-linux.sh`, `packaging/guiaagent.iss`, `.github/workflows/build.yml`, `guiaagent/workflow.py`, `guiaagent/templates.py`, `guiaagent/api.py`, `guiaagent/db.py`, `web/agents.js`, `web/app.js` |
| 10 | Spanish-first LatAm currency/deadline tuning (COP/ARS/CLP/PEN/BRL) and full-stack Portuguese (`pt`) support across workflows, templates, CLI, and UI | Done | `guiaagent/workflow.py`, `guiaagent/templates.py`, `guiaagent/api.py`, `guiaagent/cli.py`, `web/app.js`, `web/index.html`, `web/lite.html`, `tests/test_i18n_latam.py` |
| 11 | Deterministic agent tool-loop evals (`guiaagent evals --suite all`) + multilingual eval fixtures (25 total) and read-only tool dispatch fix in `runner.py` | Done | `guiaagent/evals.py`, `guiaagent/runner.py`, `guiaagent/cli.py`, `tests/test_evals.py` |
| 12 | Session search/status/locale filtering, session delete, editable follow-up sequences, and safe read-only workspace file browser | Done | `guiaagent/db.py`, `guiaagent/api.py`, `web/app.js`, `web/index.html`, `web/lite.html`, `tests/test_power_features.py` |
| 13 | Cross-platform Electron desktop shell wrapper with loopback lifecycle manager and live Node integration tests | Done | `desktop/package.json`, `desktop/main.js`, `desktop/preload.js`, `desktop/server.js`, `desktop/test/server.test.js`, `tests/test_desktop_packaging.py` |
| 14 | Local client profiles directory (`/api/clients`), session linking, personalized drafts, and workspace backup inclusion | Done | `guiaagent/db.py`, `guiaagent/workflow.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `tests/test_clients.py` |
| 15 | Interactive session checklists, payment milestone schedules (`50-50`/`50-25-25`/`40-40-20`/custom), and print-ready HTML proposal export | Done | `guiaagent/db.py`, `guiaagent/workflow.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `web/styles.css`, `tests/test_proposal_tools.py` |
| 16 | Local pipeline analytics API (`GET /api/analytics`) and live workspace metrics bar | Done | `guiaagent/db.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `web/styles.css`, `tests/test_analytics.py` |
| 17 | Keyboard command palette (`Ctrl+K`/`Cmd+K`) and scriptable CLI commands (`sessions list/export`, `clients list`, `analytics`) | Done | `guiaagent/cli.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `web/styles.css`, `tests/test_cli_commands.py`, `tests/test_web_ui.py` |
| 18 | Session tags, pinning, post-creation client re-linking, and reusable text snippets library (`/api/snippets` + backup inclusion) | Done | `guiaagent/db.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `tests/test_tags_snippets.py` |
| 19 | Multilingual scope change / addendum generator (`POST/PATCH/DELETE .../change-orders`) with approval lifecycle and printable HTML export inclusion | Done | `guiaagent/db.py`, `guiaagent/workflow.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `tests/test_change_orders.py` |
| 20 | Per-session time log (`time_entries`), effective hourly rate calculation, and `time_tracked` analytics rollup | Done | `guiaagent/db.py`, `guiaagent/api.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `tests/test_time_tracking.py` |
| 21 | Workspace health diagnostics (`GET /api/diagnostics`, `guiaagent doctor`) and formula-safe spreadsheet CSV exports (`export.csv`, `guiaagent export-csv`) | Done | `guiaagent/diagnostics.py`, `guiaagent/api.py`, `guiaagent/cli.py`, `web/index.html`, `web/lite.html`, `web/app.js`, `tests/test_diagnostics_csv.py` |

## How to check a milestone

```bash
uv run --extra dev pytest -q
uv run guiaagent evals --suite all
uv run python -m compileall -q guiaagent tests
git diff --check
```

Docs-only milestones still run the suite so the reported state is always
measured rather than assumed.