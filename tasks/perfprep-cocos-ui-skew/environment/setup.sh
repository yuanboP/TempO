#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="${1:-/workspace/cocos-engine}"
rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init
git -C "$REPO_DIR" remote add origin https://github.com/cocos/cocos-engine.git
git -C "$REPO_DIR" fetch --depth 1 origin 1524ae1db2480a90768cf0eccf1b30babcd11c0b
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
cd "$REPO_DIR"
npm ci
node native/utils/download-deps.js
npm run build
rm -rf .git native/external/.git scripts/runtime-web-adapter/.git
