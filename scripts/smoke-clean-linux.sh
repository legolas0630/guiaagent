#!/usr/bin/env bash
# Clean-machine verification for the packaged Linux tarball.
# Runs with a minimal system PATH (no uv, no repo virtualenv, no Python required)
# so it proves the PyInstaller tarball works standalone on a fresh Linux host.
set -euo pipefail

TARBALL="${1:-guiaagent-linux-x86_64.tar.gz}"
PORT="${PORT:-8792}"

export PATH="/usr/bin:/bin"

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

tar -xzf "${TARBALL}" -C "${TMP}"
BIN="${TMP}/guiaagent/guiaagent"
test -x "${BIN}"

http_request() {
  local method="$1"
  local path="$2"
  local body="${3:-}"
  local status_file="$4"
  local body_file="$5"

  exec 3<>"/dev/tcp/127.0.0.1/${PORT}"
  if [[ -n "${body}" ]]; then
    printf "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%s" \
      "${method}" "${path}" "${PORT}" "${#body}" "${body}" >&3
  else
    printf "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nConnection: close\r\n\r\n" \
      "${method}" "${path}" "${PORT}" >&3
  fi

  local raw="${TMP}/raw.http"
  cat <&3 >"${raw}"
  exec 3>&-

  awk 'NR==1 { print $2 }' "${raw}" >"${status_file}"
  awk 'BEGIN{body=0} /^\r?$/{body=1; next} body{print}' "${raw}" >"${body_file}"
}

GUIAAGENT_HOME="${TMP}/home" "${BIN}" serve --profile agents --no-browser --port "${PORT}" \
  >"${TMP}/server.log" 2>&1 &
PID=$!

HEALTHY=0
for _ in $(seq 1 50); do
  if http_request GET "/api/health" "" "${TMP}/status" "${TMP}/body" 2>/dev/null; then
    if [[ "$(cat "${TMP}/status")" == "200" ]] && grep -q '"status":"ok"' "${TMP}/body"; then
      HEALTHY=1
      break
    fi
  fi
  sleep 0.2
done

if [[ "${HEALTHY}" != "1" ]]; then
  cat "${TMP}/server.log" >&2 || true
  echo "Clean Linux smoke FAILED: server did not become healthy" >&2
  exit 1
fi

http_request GET "/api/bootstrap" "" "${TMP}/status" "${TMP}/body"
test "$(cat "${TMP}/status")" = "200"
grep -q '"profile":"agents"' "${TMP}/body"

http_request GET "/api/agents" "" "${TMP}/status" "${TMP}/body"
test "$(cat "${TMP}/status")" = "200"

http_request GET "/api/mcp/servers" "" "${TMP}/status" "${TMP}/body"
test "$(cat "${TMP}/status")" = "403"

http_request POST "/api/sessions" '{"input_text":"Necesito una landing page para mi estudio."}' "${TMP}/status" "${TMP}/body"
test "$(cat "${TMP}/status")" = "200"
grep -q '"status":"ready"' "${TMP}/body"
grep -q '"draft"' "${TMP}/body"

echo "Clean Linux tarball smoke OK: standalone binary, agents profile, MCP blocked, session/draft ready"
