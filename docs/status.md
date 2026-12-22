# Status — 2026-12-22

Snapshot of GuiaAgent as of this commit. Everything below is from the current
tree on `main`, not a plan.

## Shipped

| Area | State |
| --- | --- |
| Guided workflow (extract, draft, review, approve/export) | Working |
| Demo mode (mock extraction/drafting) | Working, no key, no network |
| Real OpenAI-compatible provider | Implemented, not end-to-end tested |
| 25 presets + custom agents | Working |
| Tool loop with workspace boundary and approval-gated writes | Working, covered by tests |
| Agent JSON import/export with ID validation | Working, covered by tests |
| Templates and local memory | Working |
| Per-agent run history | Working |
| Lite mode and standalone `/lite.html` | Working, covered by tests |
| Agent/MCP UI hidden in Lite mode; API rejects management | Working |
| MCP stdio and HTTP | Implemented and tested with a local fake server |
| Packaging (wheel bundles `web/`) and Windows `start.bat` | Implemented, covered by packaging/launch tests |
| Keyboard/responsive a11y pass on workflow and agents pages | Done, with regression tests |

## Verification

- `uv run pytest -q`: **35 passed**.
- `uv run python -m compileall -q guiaagent tests`: clean.
- `git diff --check`: clean.
- Tree clean and `main` in sync with `origin/main` after each committed change.
- Headless browser checks (milestone 5): modal focus trap and return, Escape
  close, zero console errors on Lite/Agents, no horizontal overflow at 390px.

## How to reproduce

```bash
cd guiaagent
uv sync
uv run pytest -q
uv run guiaagent selftest
uv run guiaagent serve --lite   # then open /lite.html
```

Real mode: open the app, go to Settings, choose an OpenAI-compatible provider,
and add the base URL, model, and API key. The key goes to the OS keyring.

## Known gaps

- **Real-provider path is untested end to end.** Unit tests mock the LLM client.
  A manual run with a live key is still needed before claiming the provider
  adapter works in practice.
- **No extraction/draft quality evals.** There is no fixture set measuring
  accuracy, tone, or false-positive missing fields.
- **No desktop shell.** The web UI is served over loopback and is deliberately
  shell-agnostic; Tauri/Electron packaging is future work.
- **Single-user, local-only.** No auth, no multi-tenant data, no remote sync.
- **Writes are coarse.** Approval gates exist, but there is no diff preview or
  per-file approval granularity yet.
- **Docs are single-file.** README plus two new docs; no per-module API docs.

## Next

Milestone 6 (this run) adds the changelog and this status/roadmap pair. After
that, the highest-value next step is a small eval fixture set for extraction
and drafting, since it is the only gap that can change product quality rather
than only packaging or docs.