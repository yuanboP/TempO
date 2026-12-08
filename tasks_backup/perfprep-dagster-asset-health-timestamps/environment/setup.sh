#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
export GIT_TERMINAL_PROMPT=0
export HOME="/tmp/harbor-home"
export PIP_CACHE_DIR="/tmp/harbor-pip-cache"
unset PYTHONPATH PYTHONHOME
mkdir -p "$HOME" "$PIP_CACHE_DIR"

REPO_DIR="${REPO_DIR:-/workspace/dagster}"
PARENT_COMMIT="a39652c1a60bbd48715db8feb8302e8b80a9519e"

rm -rf "$REPO_DIR"
git clone --filter=blob:none --no-checkout https://github.com/dagster-io/dagster.git "$REPO_DIR"
git -C "$REPO_DIR" fetch --depth=1 origin "$PARENT_COMMIT"
git -C "$REPO_DIR" checkout --detach "$PARENT_COMMIT"
rm -rf "$REPO_DIR/.git"

python -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install --disable-pip-version-check --upgrade pip setuptools wheel
"$REPO_DIR/.venv/bin/python" -m pip install --disable-pip-version-check \
  -e "$REPO_DIR/python_modules/dagster-pipes" \
  -e "$REPO_DIR/python_modules/libraries/dagster-shared" \
  -e "$REPO_DIR/python_modules/dagster" \
  -e "$REPO_DIR/python_modules/dagster-graphql"
