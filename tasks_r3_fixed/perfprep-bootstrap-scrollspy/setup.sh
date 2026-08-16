#!/usr/bin/env bash
set -euo pipefail

repo_dir="${REPO_DIR:-/workspace/bootstrap}"
rm -rf "$repo_dir"
git clone https://github.com/twbs/bootstrap.git "$repo_dir"
cd "$repo_dir"
git checkout --detach cfd2f3f7787ba22feb78d916956f6f73746f3ee3
rm -rf .git
npm ci --ignore-scripts --no-audit --no-fund
mkdir -p .oracle-deps
npm install --prefix .oracle-deps --no-save --package-lock=false --ignore-scripts --no-audit --no-fund jsdom@26.1.0
npm run js-compile
