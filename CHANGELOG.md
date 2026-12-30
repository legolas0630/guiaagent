# Changelog

All notable changes to GuiaAgent. This project keeps a 0.x version with no
stability promises: the API and workflow can change between releases.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Fixed

- Fixed agent tool dispatch in `guiaagent/runner.py` so read-only tools
  (`guia_read_file`, `guia_list_files`) execute safely when `allow_writes=False`
  instead of returning `"Approval required for side-effecting tools."`, while
  writes remain blocked unless `allow_writes=True`.

### Added

- Session organization & reusable snippets: session pinning (`pinned`, sorted first),
  normalized tags (`tags`), post-creation client re-linking via `PATCH /api/sessions/{id}`,
  `tag`/`pinned` filters on `GET /api/sessions`, and a full `/api/snippets` CRUD library
  (with bundle backup/restore and one-click insert into drafts).
- Scope change / addendum generator (`POST/PATCH/DELETE /api/sessions/{id}/change-orders`):
  generates polite, firm ES/PT/EN scope-change messages without inventing missing prices or
  timelines, tracks draft/approved/rejected status, and includes addenda in printable HTML
  exports.
- Local work/time log & profitability tracker (`GET/POST/DELETE /api/sessions/{id}/time-entries`):
  records billable and non-billable time per session, computes effective hourly rate against
  the session's quote/budget, and rolls up `time_tracked` into `GET /api/analytics`.
- Workspace diagnostics (`GET /api/diagnostics`, `guiaagent doctor [--json]`) checking
  SQLite integrity, schema tables, data directory writability, and bundled web assets, plus
  formula-safe spreadsheet CSV exports (`GET /api/sessions/export.csv`,
  `GET /api/clients/export.csv`, `guiaagent export-csv`, and `#exportCsvBtn` in the UI).
- Local client profiles directory (`/api/clients` CRUD + search, `GET /api/clients/{id}/sessions`)
  with session linking (`client_id` on `POST /api/sessions` and `GET /api/sessions`),
  personalized draft greetings, client notes & fallback currency injection, safe unlink on
  delete, workspace backup export/restore, and sidebar/composer UI controls.
- Proposal execution tools: auto-populated interactive session checklists
  (`PUT /api/sessions/{id}/checklist`), payment milestone schedule builder
  (`POST /api/sessions/{id}/payment-schedule` supporting `50-50`, `50-25-25`, `40-40-20`,
  and custom splits across LatAm currencies), and an XSS-safe print-ready HTML/PDF proposal
  view (`GET /api/sessions/{id}/export.html`).
- Local pipeline analytics (`GET /api/analytics`) and live `#analyticsBar` metrics strip
  summarizing session counts, approval rate, multi-currency pipeline totals, locale
  breakdown, top templates, and write-audit counts.
- Keyboard command palette (`Ctrl+K` / `Cmd+K`, `#commandPalette`) for quick session jump,
  exports, language switching, and settings, plus scriptable CLI subcommands:
  `guiaagent sessions list`, `guiaagent sessions export --format md|html|json --out`,
  `guiaagent clients list`, and `guiaagent analytics`.
- Spanish-first LatAm tuning & full-stack Portuguese (`pt`) support: extraction,
  drafts, scoping, project notes, follow-ups, 3-step sequences, quote options,
  built-in templates, CLI `--locale pt`, and 3-way ES/EN/PT web UI now handle
  `MXN`, `COP`, `ARS`, `CLP`, `PEN`/`S/`, `BRL`/`R$`, and `USD` plus LatAm
  relative deadlines (`fin de mes`, `quincena`, `próxima semana`, `fim do mês`).
- Expanded multilingual & deterministic agent tool-loop evals (`guiaagent evals
  --suite workflow|agents|all`): 20 workflow fixtures (ES/EN/PT + LatAm
  currencies) plus 5 agent tool-loop fixtures covering `guia_read_file`,
  `guia_list_files`, workspace traversal blocking, write denial when
  `allow_writes=False`, and approval-gated write staging/execution.
- Workflow power-user features: session search/status/locale filtering
  (`GET /api/sessions?search=&status=&locale=`), session delete
  (`DELETE /api/sessions/{id}`), editable & saveable follow-up sequences
  (`PUT /api/sessions/{id}/followup-sequence`), and a safe read-only workspace
  file browser (`GET /api/workspace/files`) wired into both full and Lite UIs.
- Cross-platform Electron desktop shell wrapper (`desktop/`): loopback server
  lifecycle manager (`desktop/server.js`), sandboxed `BrowserWindow`
  (`desktop/main.js`, `desktop/preload.js`), and Node integration tests
  (`desktop/test/server.test.js`) verified against the live local backend.
- Scripted live-provider verification CLI (`guiaagent check-provider`): exercises
  extraction, drafting, tool-calling roundtrip, invalid-key 401/403 mapping, and
  optional timeout enforcement against any OpenAI-compatible endpoint via
  `--base-url`, `--model`, `--api-key-env`, `--check-timeout`, and `--json`
  without mutating saved settings or the OS keyring.
- Clean-machine CI & Windows packaging: added functional Windows smoke script
  (`scripts/smoke-windows.ps1`), Windows zip artifact in `.github/workflows/build.yml`,
  clean-container `ubuntu:24.04` tarball verification (`scripts/smoke-clean-linux.sh`
  requiring no host Python/uv/curl), and a per-user Windows Inno Setup installer
  spec (`packaging/guiaagent.iss`).
- Approval UX & audit polish: added batch write resolution endpoints
  (`POST /api/agent-runs/{run_id}/writes/approve-all` and `/reject-all` with
  optional rejection reason), color-coded unified diff rendering in pending
  writes, and decision/search filtering plus summary counts on
  `GET /api/write-decisions` and `/api/write-decisions/export` wired into the
  Agents UI.
- Additional v0.2 workflows: built-in **Scoping** (`scoping`) and **Project
  notes** (`project-notes`) templates with structured drafts in ES/EN, 3-step
  **Follow-up sequences** (`POST /api/sessions/{id}/followup-sequence`, persisted,
  duplicated, backed up, and exported in Markdown), and **Quote comparison**
  (`GET /api/sessions/{id}/quote-comparison` plus a side-by-side comparison table
  in both full and Lite UIs).
- Bounded, read-only workspace context for workflow runs. The new request
  fields `context_files` (up to 8 paths) and `workspace_root` make intake and
  drafting read files through the existing tool registry, capped at 20,000
  characters per file and 30,000 characters per run. Writes are impossible by
  construction; paths outside the workspace, missing files, and budget exhaustion
  are reported per file instead of failing the run, and file bodies stay out of
  the stored metadata. Demo output stays deterministic and shows which files
  were used in the draft and in the "What I heard" panel.
- The workflow and lite pages expose a context-files field (comma/newline
  separated, read-only) and show the number of files read versus requested.
- Custom workflow templates: create, update, and delete saved templates from
  the Workflow page or `/api/templates`; built-ins are read-only, IDs are
  normalized, duplicate/builtin IDs conflict, and prompts are validated for
  `es`/`en` length and type. Saved templates resolve exactly like built-ins
  and can drive demo sessions deterministically.
- Memory versions and correction: updating a memory archives the prior value,
  `/api/memories/{key}/history` returns the versions, the UI can restore an
  older value, and sessions record `memories_used` so the result shows which
  context was applied.
- Follow-up drafts: create a follow-up from a reviewed session with an
  optional note, save the edited draft, and copy it. The follow-up reuses the
  session extraction/draft, memories, and optional template.
- Quote options: generate three tiers (essential/standard/premium) with scope,
  scaled investment, timeline, and next steps, stored on the session; the UI
  shows a comparison with the recommended tier highlighted.
- Approval metadata: approving an optional note records `approved_at` and
  `approval_note`; exports include an `## Aprobación` section with the date and
  note. The workflow UI shows the approval timestamp and note.
- Review loop: “Request changes” records a note and timestamp, sets
  `changes_requested`, and exports include an `## Cambios solicitados` section.
  The draft stays editable for another round.
- Session activity timeline: the session API now returns a chronological
  activity list with timestamps and notes, and the workflow/Lite UI renders it
  under “Siguiente paso” / “Next steps”.
- Agent run audit: the run list includes step/tool counts, a new
  `/api/agent-runs/{run_id}` detail endpoint, and the Agents page fetches the
  full step list when a past run is selected, including tool names, arguments,
  and results.
- Draft revision history: every save after the first stores the previous draft;
  the UI lists revisions and restores an older draft into the session.
- Quote option selection: choosing a tier stores `selected_quote`, highlights
  the card, and exports include an `## Opcion seleccionada` section with the
  chosen scope, investment, timeline, and next steps.
- Revision comparison: `GET /api/sessions/{id}/revisions/{revision_id}/diff`
  returns a unified diff between a saved revision and the current draft; the
  UI adds a Compare action beside Restore.
- File-write audit: `guia_write_file` now returns `created` and a unified diff
  (capped at 20k characters). The run detail shows Created/Updated paths and
  the diff, and new runs reload from `/api/agent-runs/{run_id}` to render steps.
- Apply selected quote to draft: `POST .../quote-options/apply` inserts or
  replaces a marked `## Selected quote` section without duplicating it.
- Per-file write approval: agent `guia_write_file` calls are staged in
  `agent_pending_writes` with a diff; `POST .../writes/{id}/approve` or
  `/reject` executes or skips each file, then finalizes the run.
- Write decisions audit: every approved or rejected write records a decision
  timestamp and is listed in `/api/write-decisions` and on the Agents page with
  the tool, path, run, message, result/error, and time. Pending writes are
  excluded until they are decided.
- Rejection with a reason: rejecting a staged write accepts an optional reason,
  stores it in the write result, and shows it in the audit instead of the
  generic “Write rejected.” message.
- Audit export: `GET /api/write-decisions/export` returns a versioned JSON
  snapshot with `schema`, `generated_at`, `count`, and all decisions; the
  Agents page adds Download audit JSON.
- Run transcript export: the agent run modal downloads a Markdown report with
  status, timestamps, request, response, transcript, and step-level tool
  results/writes.
- Session duplicate: POST /api/sessions/{id}/duplicate copies the current draft,
  extraction, quote options, follow-up, memories, and revisions into a new
  "Copy of ..." session ready for editing. Both the workflow and lite pages get
  a Duplicate button enabled after a session loads.
- Session rename: PATCH /api/sessions/{id} updates the title without reloading
  or discarding unsaved draft edits; the UI adds a Rename button that prompts
  for a new title and updates the header/history in place.
- Capability profiles: Lite/Core, Agents, and Full gate agent/MCP/audit
  capabilities consistently in the API and UI; `/api/bootstrap` exposes the
  active profile, capabilities, feature list, and settings. Settings can switch
  profiles, and `guiaagent serve --profile` / `./start.sh` accept the same.
- Local models: loopback HTTP endpoints (`localhost`, `127.0.0.1`, `::1`) can
  run without an API key, including Ollama/LM Studio-style
  `/v1/chat/completions` servers. The settings UI adds a local preset and
  exposes `local_model` / `api_key_required`; remote endpoints still require a
  key. This works in source, wheel, and frozen desktop builds.
- Linux/macOS launchers: `./start.sh` and `./start-lite.sh` pass through serve
  flags and support profiles.
- PyInstaller onedir spec: `packaging/guiaagent.spec` bundles the UI and console
  entry point; a Windows build was smoke-tested (help, Lite bootstrap, 403 agent
  gating, session create/draft, keyless local-model request). Installers/signing/
  clean-machine builds remain future work.
- CI build workflow: `.github/workflows/build.yml` builds Windows/Ubuntu on
  demand or version tags, smoke-tests the artifact, and uploads it. The Ubuntu
  job now runs a functional Linux smoke test and uploads a tarball with the
  executable bit intact; the run passed.
- JSON session export: `GET /api/sessions/{id}/export.json` returns the full
  session plus draft revisions and activity as a downloadable attachment; the
  workflow/Lite UI adds an Export JSON button.
- JSON backup import: `POST /api/sessions/import` restores the session, draft,
  selected quote, and revisions as a new session; the history panel adds an
  Import JSON file picker.
- JSON backup replace: `replace: true` deletes the existing session with the
  backup ID and re-imports it; the UI exposes a “Replace existing session”
  checkbox and reports whether the import replaced a session.
- Bulk JSON backup: `GET /api/export` returns every session with revisions;
  `POST /api/sessions/import-bundle` imports a bundle as new sessions. The
  history panel adds Export all and auto-detects bundles on import. The import
  accepts `replace: true` and replaces existing sessions by ID, returning a
  `replaced` count alongside `imported` and `session_ids`.
- Workspace backup contents: export now includes custom workflow templates and
  memories alongside sessions/revisions; bundle import restores missing
  templates and memories, updates them with `replace: true`, and reports
  `templates_imported`, `templates_skipped`, and `memories_imported`.
- `guiaagent-lite` and `start-lite.bat` start the standalone quick-start page
  and open `/lite.html`; `docs/packaging.md` covers wheel/venv checks, portable
  data paths, and Tauri/Electron wrapper notes. The packaging test installs the
  wheel and verifies both `guiaagent` and `guiaagent-lite`.
- The real OpenAI-compatible adapter is exercised end to end against a local
  chat-completions mock: extraction and drafting over HTTP, bearer auth and
  model passthrough, a provider HTTP 500 mapped to a 502 with an errored
  session, one retry on invalid JSON, empty-content failure, and an agent tool
  loop where the mock returns a `guia_read_file` tool call and a final answer.
  Invalid JSON twice now surfaces one clear error instead of a raw parser
  message, transport failures are not retried, and a hung endpoint is cut off
  by the named request timeout (90s, shortened in tests). No API key or
  external endpoint is needed, and demo output is untouched.

### Fixed

- `chat_json` leaked a raw `json.JSONDecodeError` ("Expecting value: ...") when
  a provider returned invalid JSON twice. Retry exhaustion is now one clear
  `LLMError` ("The model did not return valid JSON after one retry.") mapped to
  a 502. Only malformed bodies are retried: provider errors and empty answers
  surface immediately instead of being sent twice. The request timeout is now
  a named `REQUEST_TIMEOUT` (90s) instead of an inline literal, and the
  timeout path is covered by a test that holds the local provider open past a
  shortened client timeout.

### Added

- `guiaagent evals`: 16 extraction/drafting fixtures that run in demo mode with
  no API key and no network. They cover bilingual extraction (budgets, deadlines,
  weekdays, numeric dates, multi-line requirements), missing-info false
  positives, templates, memories, and draft checks for facts, CTA, tone, length,
  and no invented amounts. The command exits nonzero on failure and supports
  `--json` for machine-readable output.
- Demo-mode fixes exposed by the fixtures: English now uses `TBD` instead of
  Spanish `Por confirmar` for missing budget/deadline; project descriptions no
  longer leak budget/deadline sentences or follow-up questions; summaries are
  localized (`Entregas` vs `Deliverables`); weekday deadlines such as "Friday"
  are recognized.

### Accessibility and focus management (milestone 5)

- Modals restore focus to the control that opened them. Opening without a
  trigger no longer falls back to `<body>` when that element is gone.
- The workflow moves focus to the session heading after a new run or after a
  history item is loaded, so keyboard and screen-reader users land on the
  result instead of hunting for it.
- The draft and "next step" list are labelled by their headings. The status
  badge, draft notes, and form errors are live regions (`role="alert"` for
  errors). The memory form uses real labels and localised delete actions.
  Switching language updates `<html lang>`.
- The agents page announces saves and deletes, moves focus to the saved
  agent's heading, and returns focus to the Run button when the run modal
  closes.
- Touch targets are 44px and form text is 16px on coarse pointers, which also
  prevents iOS zoom-on-focus.

### Verified

- `uv run pytest -q`: **85 passed**, including `tests/test_web_ui.py` and the
  real-provider tool-loop test.
- `uv run guiaagent evals`: 16/16 fixtures pass, exit code 0.
- `uv run python -m compileall -q guiaagent tests`: clean.
- `git diff --check`: clean.
- Headless browser checks: Escape restores focus to `#newAgentBtn`, the Run
  button, and `#settingsBtn`; after creating a session focus is on
  `#sessionTitle`; switching to English sets `lang="en"` and translates the
  draft heading and memory labels; zero console errors on a clean full-mode
  agents load.

## 0.1.0 — initial harness slice

### Added

- Guided workflow: paste a request, extract the brief, draft a proposal email,
  then review, edit, approve, or export a Markdown file.
- Demo mode with deterministic mock extraction and drafting; no API key and no
  network calls required.
- OpenAI-compatible provider support with base URL, model, and a key stored in
  the OS keyring (never in the repo or the database).
- 25 built-in agent presets plus custom agents with system prompts, models,
  tools, and MCP servers.
- Real tool loop for agent runs: the model requests tools, the harness executes
  them under the workspace boundary, and transcripts and tool calls persist.
  Side-effecting writes require explicit `allow_writes` consent.
- Approval-gated writes and an audit trail of tool/approval events.
- Agent import/export as JSON bundles or single agents, with validation of
  every tool ID against the built-in registry and every MCP server ID against
  existing servers. Invalid entries are rejected instead of failing at run time.
- Workflow templates (landing page, automation, brand site, app, research,
  content/copy) that add a prompt addendum and are shown in the result.
- Local key/value memories included in workflow prompts, in full and Lite modes.
- Per-agent run history with reopenable runs.
- Lite mode: `--lite` starts with agents and MCP hidden and the API rejecting
  agent/MCP management. A standalone `/lite.html` page has a quick start and
  keeps only the template picker.
- Standalone `start.bat` Windows launcher: prefers `uv run`, falls back to an
  installed `guiaagent`, refuses to start when the UI is missing, and prints
  install steps instead of failing silently.
- The web UI is bundled inside the wheel, so `guiaagent serve` works from an
  installed package without a source checkout.

### Changed

- Keyboard and responsive accessibility pass on the workflow and agents pages:
  shared modal helper with Escape close, focus trap, and focus return; skip
  links and landmarks; `aria-live` status messages; visible focus outlines;
  `prefers-reduced-motion`; mobile-safe grids and modal padding.

### Fixed

- Run endpoint wiring so per-agent history is reachable and usable.
- Filter key mismatch (camelCase vs kebab-case) in cart-style selectors.
- `<video>` alt prop type error in the web UI.

### Verified

- `uv run pytest -q`: 35 passed.
- `uv run python -m compileall -q guiaagent tests`: clean.
- `git diff --check`: clean.
- Headless browser checks: modals open with focus inside, Escape closes and
  returns focus to the exact trigger, Tab cycles inside the modal, Lite and
  Agents pages have zero console errors, no horizontal overflow at 390px.

### Known gaps

- The real-provider path is implemented but not exercised end to end by tests.
- No eval fixtures for extraction quality or drafting tone.
- No desktop shell (Tauri/Electron) yet; the web UI is designed to wrap it.
- Single-user local deployment; no authentication or multi-team sharing.

See [docs/status.md](docs/status.md) for the current snapshot and
[docs/roadmap.md](docs/roadmap.md) for what comes next.