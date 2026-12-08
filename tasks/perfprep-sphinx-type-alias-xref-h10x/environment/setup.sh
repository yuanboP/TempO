#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/sphinx}"
BEFORE_SHA="f92316a2f56ce66cc1b74a2939a5db723a1a2b71"

if ! command -v git >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1; then
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git curl ca-certificates
  rm -rf /var/lib/apt/lists/*
fi

if command -v uv >/dev/null 2>&1; then
  UV_BIN="$(command -v uv)"
else
  python -m venv /tmp/uv-bootstrap
  /tmp/uv-bootstrap/bin/pip install --no-cache-dir uv
  UV_BIN=/tmp/uv-bootstrap/bin/uv
fi

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init
git -C "$REPO_DIR" remote add origin https://github.com/sphinx-doc/sphinx.git
if git -C "$REPO_DIR" fetch --depth 1 origin "$BEFORE_SHA"; then
  git -C "$REPO_DIR" checkout --detach FETCH_HEAD
  rm -rf "$REPO_DIR/.git"
else
  rm -rf "$REPO_DIR"/* "$REPO_DIR"/.git
  curl -fsSL "https://codeload.github.com/sphinx-doc/sphinx/tar.gz/$BEFORE_SHA" \
    | tar -xz --strip-components=1 -C "$REPO_DIR"
fi

cd "$REPO_DIR"
"$UV_BIN" venv --python 3.12
"$UV_BIN" pip install --python .venv/bin/python -e . --group test
.venv/bin/python -m pytest -q tests/test_domains/test_domain_py.py
