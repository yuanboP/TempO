#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app/ibis}"
BEFORE_SHA="1de88cbbbc18a969addabee34b377b2633b7e9be"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  ca-certificates curl git build-essential
rm -rf /var/lib/apt/lists/*

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git init -q "$REPO_DIR"
git -C "$REPO_DIR" remote add origin https://github.com/ibis-project/ibis.git
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
uv sync --extra databricks --group tests --no-dev
