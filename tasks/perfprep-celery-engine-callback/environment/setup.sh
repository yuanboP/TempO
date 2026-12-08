#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/celery}"
export HOME="${HOME_OVERRIDE:-/tmp/celery-task-home}"
export PIP_CACHE_DIR="$HOME/.cache/pip"
mkdir -p "$PIP_CACHE_DIR"
unset PYTHONPATH
BEFORE_SHA="ffc1aaa927e8588afca40369012272a4d2bcc399"

if ! command -v git >/dev/null 2>&1; then
    apt-get update
    apt-get install -y --no-install-recommends git ca-certificates
    rm -rf /var/lib/apt/lists/*
fi

rm -rf "$REPO_DIR"
git clone https://github.com/celery/celery.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

python3.12 -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install --upgrade pip
"$REPO_DIR/.venv/bin/python" -m pip install -e "$REPO_DIR[sqlalchemy]" -r "$REPO_DIR/requirements/test.txt"

cat > "$REPO_DIR/.task-env" <<'ENV'
Activate with: source /workspace/celery/.venv/bin/activate
Run verifier with: python /tests/oracle.py
ENV
