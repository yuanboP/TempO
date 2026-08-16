#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
repo_dir="${1:-/app}"
rm -rf "$repo_dir"
git clone --quiet https://github.com/redis/ioredis.git "$repo_dir"
cd "$repo_dir"
git checkout --quiet b47d6f168b52570fb782c204f5628e29a7356215
rm -rf .git
npm ci --ignore-scripts --no-audit --no-fund
npm run build
