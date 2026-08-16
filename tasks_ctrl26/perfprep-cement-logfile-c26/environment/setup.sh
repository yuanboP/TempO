#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${1:-/workspace/cement}"
BEFORE_SHA="dbeac7241efbf34d2a9595766dd1b2b18559873b"

if ! command -v git >/dev/null 2>&1; then
    apt-get update
    apt-get install -y --no-install-recommends git ca-certificates
    rm -rf /var/lib/apt/lists/*
fi

rm -rf "$REPO_DIR"
git clone https://github.com/datafolklabs/cement.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

mkdir -p "$REPO_DIR/.home" "$REPO_DIR/.cache/pip"
export HOME="$REPO_DIR/.home"
export PIP_CACHE_DIR="$REPO_DIR/.cache/pip"
unset PYTHONPATH
python -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install --upgrade pip
"$REPO_DIR/.venv/bin/python" -m pip install -e "$REPO_DIR" \
    pytest pytest-cov coverage mypy ruff mock pypng requests commitizen
