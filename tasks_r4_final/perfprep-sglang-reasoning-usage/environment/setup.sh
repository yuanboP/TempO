#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
export PYTHONPATH=
export HOME=/tmp/harbor-home

rm -rf /workspace/sglang "$HOME"
mkdir -p "$HOME"
git clone --filter=blob:none https://github.com/sgl-project/sglang.git /workspace/sglang
cd /workspace/sglang
git checkout --detach bf984ae65d5db3d0ab53b6aa3a85cf180c8d92d7
rm -rf .git

python3 -m venv .venv
.venv/bin/pip install --disable-pip-version-check --quiet \
  'pydantic>=2,<3' 'fastapi>=0.110' 'openai==2.6.1' orjson \
  typing_extensions jinja2 jsonschema

python3 -m compileall -q python/sglang/srt/entrypoints/openai
