#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
REPO_DIR="${REPO_DIR:-/workspace/h3}"
PARENT_COMMIT="b17dfd2be37dfadf7d10d4795c88e6e1a81696d8"

rm -rf "$REPO_DIR"
git clone https://github.com/unjs/h3.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$PARENT_COMMIT"
rm -rf "$REPO_DIR/.git"
cd "$REPO_DIR"
corepack pnpm install --frozen-lockfile
