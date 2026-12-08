#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/ansible}"
BEFORE_SHA="2a6fd25aaa50cd503aaeba993ffd2fd1ec0be512"
export HOME="${SETUP_HOME:-/tmp/ansible-task-home}"
export PIP_CACHE_DIR="$HOME/.cache/pip"
mkdir -p "$PIP_CACHE_DIR"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/ansible/ansible.git
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

if ! python3.11 -m venv "$REPO_DIR/.venv" >/dev/null 2>&1; then
    rm -rf "$REPO_DIR/.venv"
    python3.11 -m venv --without-pip "$REPO_DIR/.venv"
    "$REPO_DIR/.venv/bin/python" - <<'PY'
from pathlib import Path
from urllib.request import urlopen

Path("/tmp/get-pip.py").write_bytes(urlopen("https://bootstrap.pypa.io/get-pip.py").read())
PY
    "$REPO_DIR/.venv/bin/python" -I /tmp/get-pip.py
    rm -f /tmp/get-pip.py
fi
"$REPO_DIR/.venv/bin/python" -I -m pip install -U pip wheel 'setuptools>=66.1.0,<=72.1.0'
"$REPO_DIR/.venv/bin/python" -I -m pip install --no-build-isolation -e "$REPO_DIR"
"$REPO_DIR/.venv/bin/python" -I -m pip install pytest
