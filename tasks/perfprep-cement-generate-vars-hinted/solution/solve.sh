#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="${CEMENT_REPO:-/workspace/cement}"
PY="$REPO/.venv/bin/python"
[ -x "$PY" ] || PY=python3
cd "$REPO"
"$PY" "$HERE/reference_careful.py"
