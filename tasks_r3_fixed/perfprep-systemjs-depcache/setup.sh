#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/systemjs}"
BEFORE_SHA="7398358b5ae5f5fabc5c1709d59b1c031db56614"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  ca-certificates \
  chromium \
  git
rm -rf /var/lib/apt/lists/*

npm install --global npm@6.14.18

if [ -e "$REPO_DIR" ] && [ "$(find "$REPO_DIR" -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null)" ]; then
  echo "setup error: $REPO_DIR must be empty" >&2
  exit 1
fi

mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/systemjs/systemjs.git
git -C "$REPO_DIR" fetch -q --depth=1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
npm install --ignore-scripts --no-audit --no-fund
npm run build
