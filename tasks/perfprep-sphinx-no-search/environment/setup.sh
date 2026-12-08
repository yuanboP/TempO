#!/usr/bin/env bash
set -euo pipefail

export HOME="${HOME_OVERRIDE:-/tmp/perfprep-sphinx-home}"
mkdir -p "$HOME"
unset PYTHONPATH

readonly REPOSITORY_URL="https://github.com/sphinx-doc/sphinx.git"
readonly BEFORE_SHA="94563a398bc419ba017594bd7cce8f83e2870f9b"
readonly TARGET_DIR="${TARGET_DIR:-/workspace/sphinx}"

if command -v python3.12 >/dev/null 2>&1; then
    PYTHON_BIN=python3.12
else
    PYTHON_BIN=python3
fi

rm -rf "$TARGET_DIR"
git clone --filter=blob:none --no-checkout "$REPOSITORY_URL" "$TARGET_DIR"
git -C "$TARGET_DIR" fetch --depth 1 origin "$BEFORE_SHA"
git -C "$TARGET_DIR" checkout --detach FETCH_HEAD

rm -rf "$TARGET_DIR/.git"
git -C "$TARGET_DIR" init -q
git -C "$TARGET_DIR" config user.name "Harbor Baseline"
git -C "$TARGET_DIR" config user.email "baseline@harbor.invalid"
printf '%s\n' '.venv/' 'dist/' '*.egg-info/' '__pycache__/' > "$TARGET_DIR/.git/info/exclude"
git -C "$TARGET_DIR" add -A
git -C "$TARGET_DIR" commit -qm "baseline: sphinx before no-search support"

"$PYTHON_BIN" -m venv "$TARGET_DIR/.venv"
"$TARGET_DIR/.venv/bin/python" -m pip install --upgrade pip
"$TARGET_DIR/.venv/bin/python" -m pip install -e "$TARGET_DIR[test]"
mkdir -p "$TARGET_DIR/dist"
"$TARGET_DIR/.venv/bin/python" -m pip wheel --no-deps --wheel-dir "$TARGET_DIR/dist" "$TARGET_DIR"
cd "$TARGET_DIR"
"$TARGET_DIR/.venv/bin/python" -m pytest -q tests/test_search.py
