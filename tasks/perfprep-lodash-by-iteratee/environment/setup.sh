#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/lodash/lodash.git"
readonly BEFORE_SHA="5746169aecebf98461ba364f59c7d8ff022fca04"
readonly TARGET_DIR="${LODASH_TASK_DIR:-/root/lodash}"

rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"
cd "$TARGET_DIR"

git init -q
git remote add origin "$REPO_URL"
git fetch -q --depth 1 origin "$BEFORE_SHA"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$BEFORE_SHA"
rm -rf .git

npm install --ignore-scripts --no-audit --no-fund
