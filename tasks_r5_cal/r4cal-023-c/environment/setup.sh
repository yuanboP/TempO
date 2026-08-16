#!/bin/bash
set -euo pipefail

curl -LsSf https://astral.sh/uv/0.7.19/install.sh | sh
export PATH="/root/.local/bin:$PATH"

git clone --filter=blob:none https://github.com/vllm-project/vllm.git /app
cd /app
git checkout --detach b8c7c86533d52e70433d9718ddafdd26542191f1
rm -rf /app/.git

uv venv --python 3.12 /app/.venv
VLLM_USE_PRECOMPILED=1 uv pip install \
    --python /app/.venv/bin/python \
    --torch-backend=cpu \
    -e /app
