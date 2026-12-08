#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/root/ibis}"
BEFORE_SHA="d1ca7b2d2f29def502afba040c43ffcc0c48e368"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init
git -C "$REPO_DIR" remote add origin https://github.com/ibis-project/ibis.git
git -C "$REPO_DIR" fetch --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$BEFORE_SHA"
git clone --depth 1 https://github.com/ibis-project/testing-data.git \
    "$REPO_DIR/ci/ibis-testing-data"
rm -rf "$REPO_DIR/ci/ibis-testing-data/.git"

if ! python3.11 -m venv "$REPO_DIR/.venv"; then
    rm -rf "$REPO_DIR/.venv"
    if command -v uv >/dev/null 2>&1; then
        uv venv --seed --python python3.11 "$REPO_DIR/.venv"
    else
        echo "python3.11 venv support is required" >&2
        exit 1
    fi
fi
. "$REPO_DIR/.venv/bin/activate"
unset PYTHONPATH PYTHONHOME
python -m pip install -U pip
python -m pip install -e "$REPO_DIR[duckdb]" "pytest<9" pytest-benchmark pytest-xdist hypothesis filelock pyarrow
python -c "import ibis, duckdb, pyarrow.dataset"
rm -rf "$REPO_DIR/.git"
