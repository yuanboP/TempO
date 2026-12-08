#!/usr/bin/env bash
set -euo pipefail
readonly BEFORE_SHA="623b2c8b3ab6dc5fbeb4ad3d828703f45515e61c"
readonly REPO_DIR="${NETWORKX_REPO_DIR:-/workspace/networkx}"
readonly PYTHON_BIN="${PYTHON_BIN:-python3}"
unset PYTHONPATH PYTHONHOME
if ! command -v git >/dev/null 2>&1; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git
    rm -rf /var/lib/apt/lists/*
fi
rm -rf "$REPO_DIR"
git clone https://github.com/networkx/networkx.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"
"$PYTHON_BIN" -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install --upgrade pip
"$REPO_DIR/.venv/bin/python" -m pip install -e "$REPO_DIR[default,test]"
