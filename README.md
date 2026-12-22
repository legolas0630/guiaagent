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

Open the URL it prints (usually `http://127.0.0.1:8765`).

The app starts in **Demo mode**: it uses deterministic mock extraction and draft
generation so you can try the full flow without an API key. When you want a real
model, open **Settings**, choose an OpenAI-compatible provider, enter the base
URL and model, and add your API key. The key is stored in the OS keyring, not in
the repo or in the database.

```bash
uv sync --extra dev
uv run guiaagent selftest
uv run guiaagent run "Necesito una landing page para mi estudio."
uv run pytest -q
```

## What it does

1. **Capture** — paste a brief, email, or message. The harness stores the raw
   input and a session.
2. **Extract** — identify the project, deliverables, requirements, deadline,
   budget, tone, and missing information. Missing values are marked, not
   invented.
3. **Draft** — produce a short, professional proposal email with next steps.
4. **Review** — edit the draft in place. Saving updates the session; approving
   marks it approved and exports a Markdown file.
5. **Remember** — sessions and memories are stored locally. The v1 app keeps a
   simple memory table for future workflow extensions.

The harness is deliberately read-only in the UI. There are no email, WhatsApp,
CRM, payment, or calendar actions in v1. That is the approval boundary: side
effects are gated, visible, and human-driven.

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

- Tauri/Electron desktop packaging and auto-updates.
- More workflows: scoping, quote comparison, follow-up sequences, project notes.
- Memory for clients and preferences, with editable recall.
- Approval-gated file/shell tools with diffs and audit logs.
- Eval fixtures and regression suites for extraction quality and drafting tone.
- Spanish-first tuning, then Portuguese/English expansions.
- A real desktop shell with offline mode and local model support.

## License

MIT. See `LICENSE`.