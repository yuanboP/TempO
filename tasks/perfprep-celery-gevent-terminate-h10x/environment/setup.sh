#!/usr/bin/env bash
set -euo pipefail

unset PYTHONPATH
export PYTHONNOUSERSITE=1

repo_dir="${1:-/workspace/celery}"
before_sha="eb559a6a10ee591aa034337bfa3a31ccd0182f62"

rm -rf "$repo_dir"
mkdir -p "$repo_dir"
git init -q "$repo_dir"
git -C "$repo_dir" remote add origin https://github.com/celery/celery.git
git -C "$repo_dir" fetch -q --depth 1 origin "$before_sha"
git -C "$repo_dir" checkout -q --detach FETCH_HEAD
rm -rf "$repo_dir/.git"

python3.12 -m venv "$repo_dir/.venv"
"$repo_dir/.venv/bin/python" -m pip install -U pip setuptools wheel
"$repo_dir/.venv/bin/python" -m pip install \
  -e "$repo_dir[gevent]" \
  gevent==26.5.0 \
  pytest==8.3.3 \
  pytest-subtests==0.13.1
