#!/usr/bin/env bash
set -euo pipefail
unset PYTHONPATH

readonly REPOSITORY_URL="https://github.com/ibis-project/ibis.git"
readonly BEFORE_SHA="b1137f70679eb3dca05b794f717383afe66117da"
readonly REPO_DIR="${IBIS_REPO:-/workspace/ibis}"
readonly TOOL_ENV="${TMPDIR:-/tmp}/ibis-poetry-1.7.1"
readonly VIRTUALENV_PYZ="${TMPDIR:-/tmp}/virtualenv.pyz"

if ! command -v git >/dev/null 2>&1 || ! command -v python3.11 >/dev/null 2>&1; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git python3.11
    rm -rf /var/lib/apt/lists/*
fi

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init
git -C "$REPO_DIR" remote add origin "$REPOSITORY_URL"
git -C "$REPO_DIR" fetch --depth=1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

python3.11 -c 'import urllib.request; urllib.request.urlretrieve("https://bootstrap.pypa.io/virtualenv.pyz", "'"$VIRTUALENV_PYZ"'")'
rm -rf "$TOOL_ENV"
python3.11 "$VIRTUALENV_PYZ" -p python3.11 "$TOOL_ENV"
"$TOOL_ENV/bin/python" -m pip install --no-cache-dir "poetry==1.7.1"

cd "$REPO_DIR"
"$TOOL_ENV/bin/poetry" config virtualenvs.in-project true --local
"$TOOL_ENV/bin/poetry" env use python3.11
"$TOOL_ENV/bin/poetry" install --without dev --without docs --extras duckdb
"$TOOL_ENV/bin/poetry" run python -c 'import ibis; assert ibis.__version__ == "7.1.0"'
