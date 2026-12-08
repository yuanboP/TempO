#!/usr/bin/env bash
set -euo pipefail

SHA=6860bf32c92969480fe138e5fcff92ba00d45dff
ROOT=${TASK_ROOT:-/app}
REPO="$ROOT/pandas"

mkdir -p "$ROOT"
rm -rf "$REPO"
git init "$REPO"
git -C "$REPO" remote add origin https://github.com/pandas-dev/pandas.git
git -C "$REPO" fetch --depth=1 origin "$SHA"
git -C "$REPO" checkout --detach FETCH_HEAD

cd "$REPO"
if ! python3.11 -m venv .venv 2>/dev/null; then
    if ! command -v uv >/dev/null 2>&1; then
        python3 -m pip install --user 'uv==0.8.4'
        export PATH="$HOME/.local/bin:$PATH"
    fi
    uv python install 3.11
    uv venv --python 3.11 .venv
fi

. .venv/bin/activate
python -m pip install --upgrade 'pip==25.1.1'
python -m pip install \
    'meson-python==0.20.0' \
    'meson==1.8.3' \
    'ninja==1.11.1.4' \
    'wheel==0.45.1' \
    'Cython==3.1.2' \
    'numpy==2.2.6' \
    'versioneer[toml]==0.29' \
    'pytest==8.4.1' \
    'hypothesis==6.135.26' \
    'python-dateutil==2.9.0.post0' \
    'tzdata==2025.2'
python -m pip install -e . --no-build-isolation

rm -rf .git
