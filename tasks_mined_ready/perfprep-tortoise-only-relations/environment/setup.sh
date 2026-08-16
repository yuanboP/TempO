#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
unset PYTHONPATH

REPO_DIR="${REPO_DIR:-/app/tortoise-orm}"
VENV_DIR="${VENV_DIR:-/opt/tortoise-venv}"
PARENT_COMMIT="2aa49adca16930a20ecfd2ffc83c16a2fbc26a08"

rm -rf "$REPO_DIR" "$VENV_DIR"
mkdir -p "$(dirname "$REPO_DIR")" "$(dirname "$VENV_DIR")"
git clone https://github.com/tortoise/tortoise-orm.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach "$PARENT_COMMIT"
test "$(git rev-parse HEAD)" = "$PARENT_COMMIT"
rm -rf .git

python3 -m venv "$VENV_DIR"
PIP_DISABLE_PIP_VERSION_CHECK=1 "$VENV_DIR/bin/pip" install --no-cache-dir -e . \
    "aiosqlite==0.20.0" "pypika-tortoise==0.6.5" "iso8601==2.1.0" "pytz==2026.3.post1"
