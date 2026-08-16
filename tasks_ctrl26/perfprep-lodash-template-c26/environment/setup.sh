#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY_URL="https://github.com/lodash/lodash.git"
readonly REVISION="fe8d32eda854377349a4f922ab7655c8e5df9a0b"
readonly REPO_DIR="${REPO_DIR:-/workspace/lodash}"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin "$REPOSITORY_URL"
git -C "$REPO_DIR" fetch -q --depth 1 origin "$REVISION"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
npm install --ignore-scripts --no-audit --no-fund
npm run build:main
