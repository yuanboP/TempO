#!/usr/bin/env bash
set -euo pipefail
repo_dir="${WEBPACK_REPO:-/workspace/webpack}"
rm -rf "$repo_dir"
mkdir -p "$repo_dir"
cd "$repo_dir"
git init
git remote add origin https://github.com/webpack/webpack.git
git fetch --depth=1 origin ad37f010b7677bbd9efa5432f2445bdf2de3062f
git checkout --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "ad37f010b7677bbd9efa5432f2445bdf2de3062f"
rm -rf .git
export COREPACK_HOME="${COREPACK_HOME:-/tmp/perfprep-corepack}"
corepack prepare yarn@1.22.22 --activate
corepack yarn install --frozen-lockfile
