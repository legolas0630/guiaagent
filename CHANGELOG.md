# Changelog

All notable changes to GuiaAgent. This project keeps a 0.x version with no
stability promises: the API and workflow can change between releases.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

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

### Verified

- `uv run pytest -q`: 39 passed, including `tests/test_evals.py`.
- `uv run guiaagent evals`: 16/16 fixtures pass, exit code 0.
- `uv run python -m compileall -q guiaagent tests`: clean.
- `git diff --check`: clean.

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