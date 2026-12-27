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

1. **Live-provider check.** Manual and scripted run against a real
   OpenAI-compatible endpoint, including failure and timeout paths, so the
   provider claim is backed by an external execution. The adapter itself is
   already covered offline by `tests/test_real_provider.py`; this is the live
   follow-up.
2. **Better approval UX.** Diff preview for writes, per-file or per-tool
   granularity, and an audit view that explains what was approved.
3. **More workflows.** Scoping, quote comparison, follow-up sequences, and
   project notes built on the same extract/draft/review loop.

## Later (v0.3+)

- Tauri/Electron desktop shell around the packaged wheel, with window and
  update ownership. The web API stays the contract.
- Spanish-first tuning, then Portuguese/English expansion.
- Local model support and offline mode for the core workflow.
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
| 8 | Capability profiles (Lite/Core, Agents, Full), `/api/bootstrap`, Linux launchers, and a PyInstaller onedir skeleton | Done, with Windows smoke test | `guiaagent/features.py`, `guiaagent/api.py`, `guiaagent/cli.py`, `packaging/guiaagent.spec`, `start.sh`, `start-lite.sh`, `tests/test_profiles.py` |

## How to check a milestone

```bash
uv run pytest -q
uv run python -m compileall -q guiaagent tests
git diff --check
```

Docs-only milestones still run the suite so the reported state is always
measured rather than assumed.