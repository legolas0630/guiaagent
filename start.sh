#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v uv >/dev/null 2>&1; then
  exec uv run guiaagent serve "$@"
fi

if command -v guiaagent >/dev/null 2>&1; then
  exec guiaagent serve "$@"
fi

echo "GuiaAgent needs uv or an installed guiaagent command." >&2
echo "Install uv from https://docs.astral.sh/uv/ or install the wheel with: pip install guiaagent" >&2
exit 1