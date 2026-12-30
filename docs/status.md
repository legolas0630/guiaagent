# Status — 2026-12-29

Snapshot of GuiaAgent as of this commit. Everything below is from the current
tree on `main`, not a plan.

## Shipped

| Area | State |
| --- | --- |
| Guided workflow (extract, draft, review, approve/export) | Working |
| Demo mode (mock extraction/drafting) | Working, no key, no network |
| Real OpenAI-compatible provider | Adapter and agent tool loop exercised end to end against a local OpenAI-compatible mock: extraction/draft HTTP, auth/model passthrough, 500 mapping, invalid-JSON retry, empty content, one clear 502 when invalid JSON repeats, and a `guia_read_file` tool call with a final answer. Transport failures are not retried and a hung endpoint is cut off by a named 90s timeout (shortened in tests). Scripted CLI `guiaagent check-provider` exercises extraction, draft, tool-calling roundtrip, invalid-key 401/403 mapping, and optional timeout probe. A live external endpoint run with a real key is still manual |
| 25 presets + custom agents | Working |
| Tool loop with workspace boundary and approval-gated writes | Working, covered by tests |
| Agent JSON import/export with ID validation | Working, covered by tests |
| Templates and local memory | Working, including 8 built-in templates (ES/PT/EN, with Scoping and Project notes), custom saved templates, memory versions/correction, and used-memory tracing |
| Spanish-first LatAm tuning & Portuguese (`pt`) support | Working across extraction, drafts, scoping, project notes, follow-ups, sequences, quote options, templates, CLI `--locale pt`, and 3-way ES/EN/PT UI (MXN/COP/ARS/CLP/PEN/BRL/USD + LatAm deadlines) |
| Per-agent run history | Working, with step/tool counts and a detail view |
| File-write audit: write results include a unified before/after diff | Working |
| Follow-up drafts and editable 3-step follow-up sequences | Working, with single follow-up edit/copy plus editable 3-step cadence (`POST`/`PUT .../followup-sequence`), duplication, backup, and Markdown export |
| Review loop: approve with note/timestamp or request changes with note/timestamp; exports include both sections | Working |
| Session activity timeline: intake, extraction, draft, price options, follow-up, changes, and approval with timestamps | Working |
| Draft revision history: previous drafts are saved and restorable | Working |
| Revision comparison: unified diff between a saved revision and the current draft | Working |
| Approval metadata: note + timestamp, and approval section in Markdown exports | Working |
| Quote options & side-by-side comparison: three tiers with scope, investment, timeline, next steps, comparison matrix (`GET .../quote-comparison`), and UI comparison table | Working |
| Quote option selection: choose a tier, highlight it, and include it in exports | Working |
| Apply selected quote to draft: inserts/replaces a marked Selected quote section | Working |
| JSON session export: session plus revisions/activity/downloadable file | Working |
| JSON backup import: restore a session and revisions as a new session | Working |
| JSON backup replace: optional replace-existing import by original session ID | Working |
| Bulk JSON backup: export all sessions/revisions and import a bundle | Working |
| Bulk bundle replace: import a bundle and replace existing sessions by ID | Working |
| Workspace backup: export/import custom templates and memories with sessions | Working |
| Session management: search/status/locale filter (`GET /api/sessions`), duplicate, rename, and delete (`DELETE /api/sessions/{id}`) | Working |
| Capability profiles: Lite/Core, Agents, and Full gate features in API and UI | Working |
| Local models: keyless loopback OpenAI-compatible endpoints (Ollama/LM Studio style) | Working, covered by provider tests |
| Write decisions audit: timestamped approve/reject history with run context, decision/search filters, summary counts, and filtered JSON export | Working |
| Per-file and batch write approval: agent writes are staged with color-coded unified diffs; approve/reject per file or batch (`approve-all` / `reject-all`) with optional rejection reasons | Working |
| Lite mode and standalone `/lite.html` | Working, covered by tests |
| Extraction/draft & agent tool-loop evals (25 fixtures: 20 ES/EN/PT workflow + 5 agent tool-loop) | Working, covered by `tests/test_evals.py` (`guiaagent evals --suite all`) |
| Agent/MCP UI hidden in Lite mode; API rejects management | Working |
| MCP stdio and HTTP | Implemented and tested with a local fake server |
| Packaging (wheel bundles `web/`) and Windows/Linux launchers (`start.bat`, `start-lite.bat`, `start.sh`, `start-lite.sh`) | Implemented; installed wheel and `guiaagent-lite` are covered by packaging/launch tests |
| PyInstaller onedir spec, Electron desktop shell (`desktop/`), & Windows Inno Setup spec (`packaging/guiaagent.iss`) | Linux frozen binary built and verified locally with both `smoke-linux.sh` and `smoke-clean-linux.sh`; Electron lifecycle verified against live backend via `node --test desktop/test/server.test.js`; code signing/notarization still requires signing certificates |
| CI build matrix | GitHub Actions matrix for Windows/Ubuntu: Linux smoke test + clean `ubuntu:24.04` container tarball smoke test (`scripts/smoke-clean-linux.sh`), functional Windows smoke test (`scripts/smoke-windows.ps1`), and zip/tarball artifacts |
| Keyboard/responsive a11y pass on workflow and agents pages | Done, with regression tests |
| Accessibility/focus pass: labelled controls, live regions, focus return on modal close, focus to result, 44px touch targets | Done, with regression tests and headless browser checks |
| Bounded read-only workflow context files (up to 8, 20k chars/file, 30k/run, traversal-blocked) + safe read-only workspace file browser (`GET /api/workspace/files`) | Working, covered by tests; demo fills open budget/deadline fields |
| Local client profiles directory (`/api/clients` CRUD + search, `GET /api/clients/{id}/sessions`), session linking (`client_id`), personalized drafts/notes/currency fallback, and bundle backup/restore | Working, covered by `tests/test_clients.py` |
| Interactive session checklists (`PUT .../checklist`), payment milestone schedules (`POST .../payment-schedule`, `50-50`/`50-25-25`/`40-40-20`/custom), and XSS-safe print-ready HTML/PDF proposal export (`GET .../export.html`) | Working, covered by `tests/test_proposal_tools.py` |
| Local pipeline analytics (`GET /api/analytics`) and live `#analyticsBar` metrics strip (approval rate, multi-currency pipeline, locale/template/client/write-audit counts) | Working, covered by `tests/test_analytics.py` |
| Keyboard command palette (`Ctrl+K`/`Cmd+K`) and scriptable CLI commands (`sessions list`, `sessions export --format md\|html\|json`, `clients list`, `analytics`) | Working, covered by `tests/test_cli_commands.py` and `tests/test_web_ui.py` |
| Session tags, pinning, post-creation client re-linking, and reusable text snippets library (`/api/snippets` + bundle backup/restore + one-click draft insert) | Working, covered by `tests/test_tags_snippets.py` |
| Multilingual scope change / addendum generator (`POST/PATCH/DELETE .../change-orders`) with approval lifecycle and printable HTML export inclusion | Working, covered by `tests/test_change_orders.py` |
| Per-session work/time log (`GET/POST/DELETE .../time-entries`), effective hourly rate calculation, and `time_tracked` rollup in `/api/analytics` | Working, covered by `tests/test_time_tracking.py` |
| Workspace diagnostics (`GET /api/diagnostics`, `guiaagent doctor`) and formula-safe spreadsheet CSV exports (`GET /api/sessions/export.csv`, `GET /api/clients/export.csv`, `guiaagent export-csv`) | Working, covered by `tests/test_diagnostics_csv.py` |

## Verification

- `uv run --extra dev pytest -q`: **203 passed** (covering real-provider
  adapter, scripted `check-provider`, LatAm Spanish & Portuguese i18n, agent
  tool-loop & multilingual evals, batch write approval and audit filters,
  session search/delete/editable sequences/workspace file browser, local client
  directory & linking, checklists/payment schedules/printable HTML export,
  pipeline analytics, scriptable CLI & command palette, session tags/pinning &
  reusable snippets, scope change addenda, session time log & effective hourly
  rate, workspace `doctor` diagnostics & CSV exports, Electron desktop wrapper
  Node tests, wheel packaging, and UI wiring).
- `uv run guiaagent evals --suite all`: **25/25 fixtures pass** (20 ES/EN/PT
  workflow fixtures + 5 deterministic agent tool-loop fixtures), exit code 0.
- `uv run guiaagent selftest`: clean, exit code 0.
- `node --test desktop/test/server.test.js`: **4/4 passed** (including live
  spawning, health/bootstrap check, MCP 403 gate, and clean shutdown of the
  local GuiaAgent server).
- Real PyInstaller Linux frozen binary built from `packaging/guiaagent.spec`
  and verified end to end with both `scripts/smoke-linux.sh` and
  `scripts/smoke-clean-linux.sh` (restricted `PATH="/usr/bin:/bin"`, zero host
  Python/uv/curl dependencies).
- `uv run python -m compileall -q guiaagent tests`: clean.
- `node --check web/app.js web/agents.js web/modal.js desktop/main.js desktop/preload.js desktop/server.js`: clean.
- `bash -n scripts/smoke-linux.sh scripts/smoke-clean-linux.sh start.sh start-lite.sh`: clean.
- `git diff --check`: clean.
- Headless browser checks (context files): filling the context field with
  `brief.txt` reads it, shows `1 / 1` in "What I heard", fills an open budget
  from the file (`$25,000 MXN`), and lists the file in the draft; a missing
  path shows `0 / 1`, adds no context line, and still returns a draft; the
  same flow works on `/lite.html`; zero console errors after reload.
- Headless browser checks (milestone 5): modal focus trap and return to the
  opening control (`#newAgentBtn`, the Run button, `#settingsBtn`), Escape
  close, focus on `#sessionTitle` after a new run, `lang="en"` after switching
  languages, translated labels, zero console errors on a clean full-mode agents
  load, no horizontal overflow at 390px.
- Headless browser checks (session management): duplicate creates a
  “Copy of ...” session with the draft intact and updates history; rename via
  a stubbed prompt changes the header and history while the draft body stays
  “Draft body”; messages are localized.
- Capability/profile checks: Lite returns 403 for agent/MCP/write-audit routes
  while still running the draft workflow; Agents allows agents and the audit but
  blocks MCP; Full allows MCP. `/api/bootstrap` exposes the active profile and
  enabled features.
- Local-model checks: a loopback OpenAI-compatible server works with no API key;
  `/api/settings` reports `local_model: true` and `api_key_required: false`;
  remote HTTPS still requires a key. The local preset fills the Ollama URL and
  leaves the key blank.
- Frozen-build smoke test: Windows PyInstaller onedir build verified locally
  (help, Lite bootstrap, 403 agent gating, session create/draft, keyless local
  model), Linux PyInstaller onedir binary + tarball verified locally and in
  GitHub Actions run `52083297107`. CI also runs `scripts/smoke-windows.ps1`
  and the clean `ubuntu:24.04` container check (`scripts/smoke-clean-linux.sh`).

## How to reproduce

```bash
cd guiaagent
uv sync --frozen --all-extras
uv run --extra dev pytest -q
uv run guiaagent evals --suite all
uv run guiaagent selftest
node --test desktop/test/server.test.js
uv run guiaagent serve --lite   # then open /lite.html
```

Live provider check:

```bash
GUIAAGENT_API_KEY="sk-..." uv run guiaagent check-provider \
  --base-url https://api.openai.com/v1 \
  --model gpt-4o-mini \
  --check-timeout
```

Real mode in UI: open the app, go to Settings, choose an OpenAI-compatible
provider, and add the base URL, model, and API key. The key goes to the OS
keyring.

## Known gaps

- **Live external provider execution is still manual.** The adapter, agent tool
  loop, and `guiaagent check-provider` CLI are covered against local mocks; a
  manual run with a real external API key is still needed before claiming a
  specific external vendor endpoint works end to end.
- **Demo context use is narrow.** Demo mode reads context files only to fill
  budget/deadline gaps and to list them in the draft; richer semantic use of
  document bodies needs a real model.
- **No code signing or auto-updater yet.** PyInstaller onedir builds, Electron
  desktop shell (`desktop/`), Windows Inno Setup spec (`packaging/guiaagent.iss`),
  and clean-container Linux CI checks exist; Authenticode/macOS signing and
  auto-updates require signing certificates and release hosting.
- **No true lazy module loading.** Profiles gate capabilities in the API/UI,
  but the same application still imports its modules. Measured on this machine,
  importing the full API took about 1.09s, while `runner` and `mcp` added only
  ~1.8ms combined; core dependencies (httpx/pydantic/keyring) dominate. Lazy
  loading is therefore not worth the routing complexity yet. Revisit if optional
  modules become genuinely heavy (local models, document parsers, browser
  automation).
- **Single-user, local-only.** No auth, no multi-tenant data, no remote sync.
- **Writes are approval-gated, not a general workflow engine.** Per-file and
  batch writes, diffs, reasons, and a filterable audit exist, but this is not a
  full enterprise automation or integration bus.
- **Docs are spread across README/status/roadmap/packaging**, not per-module API
  references.

## Next

Milestones 9–21 delivered the scripted `guiaagent check-provider` CLI,
clean-machine Linux container verification, functional Windows CI smoke testing
and Inno Setup spec, batch write approvals with color-coded diffs and audit
filtering, v0.2 workflows (scoping, project notes, editable 3-step follow-up
sequences, and quote comparison), Spanish-first LatAm tuning + full-stack
Portuguese (`pt`) support, deterministic agent tool-loop evals (catching and
fixing a read-only tool dispatch bug in `runner.py`), session search/delete +
workspace file browser, the Electron desktop wrapper (`desktop/`), local client
profiles directory & session linking, interactive checklists + payment
milestone schedules + print-ready HTML/PDF proposal export, local pipeline
analytics (`GET /api/analytics` + metrics bar), the `Ctrl+K`/`Cmd+K` command
palette + scriptable CLI (`sessions`, `clients`, `analytics`), session
tags/pinning & reusable snippets library, multilingual scope-change addenda,
per-session time tracking with effective hourly rate calculation, and workspace
`doctor` diagnostics + formula-safe spreadsheet CSV exports. The remaining
external-dependency steps are running `guiaagent check-provider` against a real
vendor API key and configuring signing certificates for public desktop
installer distribution.