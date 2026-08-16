#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="${REPO_DIR:-/workspace/ansible}"
PY="$REPO/.venv/bin/python"
[ -x "$PY" ] || PY=python3
"$PY" "$HERE/reference_careful.py" "$REPO"
