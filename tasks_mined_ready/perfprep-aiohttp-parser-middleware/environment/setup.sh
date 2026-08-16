#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PYTHONPATH=
export AIOHTTP_NO_EXTENSIONS=1
REPO_DIR=/app/aiohttp
rm -rf "$REPO_DIR"
mkdir -p /app
git clone https://github.com/aio-libs/aiohttp.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach 7d7892044c6fe663a566e78c58e5fd25ac6d57b1
rm -rf .git
python -m pip install -e .
python - <<'PY'
import aiohttp
print(aiohttp.__version__)
PY
