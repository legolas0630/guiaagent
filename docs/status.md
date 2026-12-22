# Status — 2026-12-22

Snapshot of GuiaAgent as of this commit. Everything below is from the current
tree on `main`, not a plan.

## Shipped

| Area | State |
| --- | --- |
| Guided workflow (extract, draft, review, approve/export) | Working |
| Demo mode (mock extraction/drafting) | Working, no key, no network |
| Real OpenAI-compatible provider | Adapter exercised end to end against a local OpenAI-compatible mock (HTTP path, auth/model passthrough, 500 mapping, invalid-JSON retry, empty content); a live external endpoint is still manual |
| 25 presets + custom agents | Working |
| Tool loop with workspace boundary and approval-gated writes | Working, covered by tests |
| Agent JSON import/export with ID validation | Working, covered by tests |
| Templates and local memory | Working |
| Per-agent run history | Working |
| Lite mode and standalone `/lite.html` | Working, covered by tests |
| Extraction/draft evals (16 fixtures, demo mode) | Working, covered by `tests/test_evals.py` |
| Agent/MCP UI hidden in Lite mode; API rejects management | Working |
| MCP stdio and HTTP | Implemented and tested with a local fake server |
| Packaging (wheel bundles `web/`) and Windows `start.bat` | Implemented, covered by packaging/launch tests |
| Keyboard/responsive a11y pass on workflow and agents pages | Done, with regression tests |
| Accessibility/focus pass: labelled controls, live regions, focus return on modal close, focus to result, 44px touch targets | Done, with regression tests and headless browser checks |
| Bounded read-only workflow context files (up to 8, 20k chars/file, 30k/run, traversal-blocked) | Working, covered by tests; demo fills open budget/deadline fields |

## Verification

- `uv run pytest -q`: **63 passed** (5 new real-provider adapter tests).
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

- **Real-provider path is untested end to end.** Unit tests mock the LLM client.
  A manual run with a live key is still needed before claiming the provider
  adapter works in practice.
- **No demo-mode evals for the agent tool loop.** Evals cover extraction and
  drafting only; tool-loop behavior is covered by unit tests with a fake model.
- **Demo context use is narrow.** Demo mode reads context files only to fill
  budget/deadline gaps and to list them in the draft; richer semantic use of
  document bodies needs a real model.
- **No desktop shell.** The web UI is served over loopback and is deliberately
  shell-agnostic; Tauri/Electron packaging is future work.
- **Single-user, local-only.** No auth, no multi-tenant data, no remote sync.
- **Writes are coarse.** Approval gates exist, but there is no diff preview or
  per-file approval granularity yet.
- **Docs are single-file.** README plus two new docs; no per-module API docs.

## Next

Milestone 7 adds 16 extraction/draft fixtures runnable in demo mode. After
that, the highest-value next step is a real-provider end-to-end check, since
it is the only remaining gap that can change product behavior rather than only
packaging, docs, or demo-path quality.