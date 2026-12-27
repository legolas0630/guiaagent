# Status — 2026-12-22

Snapshot of GuiaAgent as of this commit. Everything below is from the current
tree on `main`, not a plan.

## Shipped

| Area | State |
| --- | --- |
| Guided workflow (extract, draft, review, approve/export) | Working |
| Demo mode (mock extraction/drafting) | Working, no key, no network |
| Real OpenAI-compatible provider | Adapter and agent tool loop exercised end to end against a local OpenAI-compatible mock: extraction/draft HTTP, auth/model passthrough, 500 mapping, invalid-JSON retry, empty content, one clear 502 when invalid JSON repeats, and a `guia_read_file` tool call with a final answer. Transport failures are not retried and a hung endpoint is cut off by a named 90s timeout (shortened in tests). A live external endpoint is still manual |
| 25 presets + custom agents | Working |
| Tool loop with workspace boundary and approval-gated writes | Working, covered by tests |
| Agent JSON import/export with ID validation | Working, covered by tests |
| Templates and local memory | Working, including custom saved templates, memory versions/correction, and used-memory tracing |
| Per-agent run history | Working, with step/tool counts and a detail view |
| File-write audit: write results include a unified before/after diff | Working |
| Follow-up drafts from a session, with notes and save/copy | Working |
| Review loop: approve with note/timestamp or request changes with note/timestamp; exports include both sections | Working |
| Session activity timeline: intake, extraction, draft, price options, follow-up, changes, and approval with timestamps | Working |
| Draft revision history: previous drafts are saved and restorable | Working |
| Revision comparison: unified diff between a saved revision and the current draft | Working |
| Approval metadata: note + timestamp, and approval section in Markdown exports | Working |
| Quote options: three tiers with scope, investment, timeline, and next steps | Working |
| Quote option selection: choose a tier, highlight it, and include it in exports | Working |
| Apply selected quote to draft: inserts/replaces a marked Selected quote section | Working |
| JSON session export: session plus revisions/activity/downloadable file | Working |
| JSON backup import: restore a session and revisions as a new session | Working |
| JSON backup replace: optional replace-existing import by original session ID | Working |
| Bulk JSON backup: export all sessions/revisions and import a bundle | Working |
| Bulk bundle replace: import a bundle and replace existing sessions by ID | Working |
| Workspace backup: export/import custom templates and memories with sessions | Working |
| Session duplicate: copy draft, revisions, quote options, and follow-up into a new editable session | Working |
| Session rename: update the title without losing unsaved draft edits | Working |
| Capability profiles: Lite/Core, Agents, and Full gate features in API and UI | Working |
| Local models: keyless loopback OpenAI-compatible endpoints (Ollama/LM Studio style) | Working, covered by provider tests |
| Write decisions audit: timestamped approve/reject history with run context | Working |
| Per-file write approval: agent writes are staged with a diff; approve/reject each file | Working |
| Lite mode and standalone `/lite.html` | Working, covered by tests |
| Extraction/draft evals (16 fixtures, demo mode) | Working, covered by `tests/test_evals.py` |
| Agent/MCP UI hidden in Lite mode; API rejects management | Working |
| MCP stdio and HTTP | Implemented and tested with a local fake server |
| Packaging (wheel bundles `web/`) and Windows `start.bat` / `start-lite.bat` | Implemented; installed wheel and `guiaagent-lite` are covered by packaging/launch tests |
| PyInstaller onedir spec | Built and smoke-tested on Windows; Linux CI smoke-tested; clean-machine/installer/signing still unverified |
| CI build matrix | GitHub Actions passed for Windows/Ubuntu; Linux smoke test and tarball verified |
| Keyboard/responsive a11y pass on workflow and agents pages | Done, with regression tests |
| Accessibility/focus pass: labelled controls, live regions, focus return on modal close, focus to result, 44px touch targets | Done, with regression tests and headless browser checks |
| Bounded read-only workflow context files (up to 8, 20k chars/file, 30k/run, traversal-blocked) | Working, covered by tests; demo fills open budget/deadline fields |

## Verification

- `uv run pytest -q`: **144 passed** (8 real-provider adapter tests, including
  the agent tool loop, the malformed-JSON-twice 502, and the read-timeout
  502; plus custom-template coverage).
- `uv run guiaagent evals`: **16/16 fixtures pass**, exit code 0.
- `uv run python -m compileall -q guiaagent tests`: clean.
- `git diff --check`: clean.
- Tree clean and `main` in sync with `origin/main` after each committed change.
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
- Frozen-build smoke test: a Windows PyInstaller onedir build ran `--help`,
  served Lite UI/API, returned 403 for `/api/agents`, handled session
  create/draft, and completed a real (mock-provider) local-model request with
  no API key using a loopback base URL. Linux builds, clean machines, signing,
  and installers are not yet verified.
- GitHub Actions run `52083297107` passed for Windows and Ubuntu. The Ubuntu
  job ran the functional Linux smoke test (`agents` profile, MCP 403, session
  and draft ready) and produced `guiaagent-linux-x86_64.tar.gz` with the
  executable bit preserved.

## How to reproduce

```bash
cd guiaagent
uv sync
uv run pytest -q
uv run guiaagent evals
uv run guiaagent selftest
uv run guiaagent serve --lite   # then open /lite.html
```

Real mode: open the app, go to Settings, choose an OpenAI-compatible provider,
and add the base URL, model, and API key. The key goes to the OS keyring.

## Known gaps

- **Live external provider is untested.** Local-mock tests cover the adapter and agent tool loop; a manual run with a real key is still needed before claiming the provider works against a live endpoint.
- **No demo-mode evals for the agent tool loop.** Evals cover extraction and drafting only; the real-provider tool loop is covered by the local mock test.
- **Demo context use is narrow.** Demo mode reads context files only to fill
  budget/deadline gaps and to list them in the draft; richer semantic use of
  document bodies needs a real model.
- **No desktop shell yet.** A PyInstaller onedir spec and Windows smoke-tested
  build exist; Linux builds, clean-machine tests, installers, and signing remain.
- **No true lazy module loading.** Profiles gate capabilities in the API/UI,
  but the same application still imports its modules. Measured on this machine,
  importing the full API took about 1.09s, while `runner` and `mcp` added only
  ~1.8ms combined; core dependencies (httpx/pydantic/keyring) dominate. Lazy
  loading is therefore not worth the routing complexity yet. Revisit if optional
  modules become genuinely heavy (local models, document parsers, browser
  automation).
- **Single-user, local-only.** No auth, no multi-tenant data, no remote sync.
- **Writes are approval-gated, not a general workflow engine.** Per-file writes,
  diffs, reasons, and an audit exist, but this is not a full enterprise automation
  or integration bus.
- **Docs are spread across README/status/roadmap/packaging**, not per-module API
  references.

## Next

Milestone 7 added 16 extraction/draft fixtures runnable in demo mode and a
local-mock real-provider suite, including the agent tool loop. Capability
profiles, a Linux launcher, and a Windows PyInstaller onedir smoke test are now
in place. The next highest-value steps are a live external provider check with
a real key and a Linux/clean-machine build. Lazy module loading is deliberately
deferred unless optional modules become heavy.