#!/usr/bin/env bash
set -euo pipefail

BIN="${1:-dist-exe/guiaagent/guiaagent}"
PORT="${PORT:-8791}"
TMP="$(mktemp -d)"
PID=""

cleanup() {
  if [[ -n "${PID}" ]]; then
    kill "${PID}" 2>/dev/null || true
    wait "${PID}" 2>/dev/null || true
  fi
  rm -rf "${TMP}"
}
trap cleanup EXIT

GUIAAGENT_HOME="${TMP}/home" "${BIN}" serve --profile agents --no-browser --port "${PORT}" \
  >"${TMP}/server.log" 2>&1 &
PID=$!

for _ in $(seq 1 50); do
  if curl -fsS "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done

curl -fsS "http://127.0.0.1:${PORT}/api/health" | grep -q '"status":"ok"'
curl -fsS "http://127.0.0.1:${PORT}/api/bootstrap" | grep -q '"profile":"agents"'
test "$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}/api/agents")" = "200"
test "$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}/api/mcp/servers")" = "403"

curl -fsS -X POST "http://127.0.0.1:${PORT}/api/sessions" \
  -H 'Content-Type: application/json' \
  -d '{"input_text":"Necesito una landing page para mi estudio."}' \
  -o "${TMP}/session.json"

python3 - "${TMP}/session.json" <<'PY'
import json
import sys

session = json.load(open(sys.argv[1], encoding="utf-8"))
assert session.get("status") == "ready", session.get("status")
assert session.get("draft"), "session has no draft"
print("Linux smoke OK: agents profile, MCP blocked, session/draft ready")
PY