#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=/workspace/celery
VENV_DIR=/workspace/.venv
BEFORE_SHA=5c21d4a4ea7b06b48a5c78742d62b41df4e8343c

rm -rf "$REPO_DIR" "$VENV_DIR"
git clone --filter=blob:none https://github.com/celery/celery.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

unset PYTHONPATH
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --disable-pip-version-check --upgrade pip setuptools wheel
"$VENV_DIR/bin/python" -m pip install --disable-pip-version-check -e "$REPO_DIR"

test ! -e "$REPO_DIR/.git"
cd "$REPO_DIR"
"$VENV_DIR/bin/python" -c 'import celery; print(celery.__version__)'
