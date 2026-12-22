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
- [x] Keyboard/responsive accessibility pass and its regression tests.
- [ ] Docs: changelog, status snapshot, this roadmap (milestone 6).

## Next (v0.2)

1. **Extraction and drafting evals.** A small fixture set with expected fields
   and tone checks, runnable in demo mode. This is the first step that measures
   product quality instead of only wiring.
2. **Real-provider end-to-end check.** Manual and scripted run against a live
   OpenAI-compatible endpoint, including failure and timeout paths, so the
   provider adapter claim is backed by execution.
3. **Better approval UX.** Diff preview for writes, per-file or per-tool
   granularity, and an audit view that explains what was approved.
4. **More workflows.** Scoping, quote comparison, follow-up sequences, and
   project notes built on the same extract/draft/review loop.
5. **Memory that is editable and explainable.** Client and preference memories
   with recall and correction, not just inclusion in a prompt.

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
| 5 | UI accessibility/responsive pass on workflow and agents pages | Done | `web/modal.js`, `web/styles.css`, `tests/test_web_ui.py` |
| 6 | Docs/roadmap/status and a concise CHANGELOG | This run | `CHANGELOG.md`, `docs/status.md`, `docs/roadmap.md` |

## How to check a milestone

```bash
uv run pytest -q
uv run python -m compileall -q guiaagent tests
git diff --check
```

Docs-only milestones still run the suite so the reported state is always
measured rather than assumed.