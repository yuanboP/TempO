#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${PIXI_REPO:-/workspace/pixijs}"
BEFORE_SHA="a1c4e98c2aa1d749f519502ee470dff82006c2c5"
PUBLIC_URL="https://github.com/pixijs/pixijs.git"

rm -rf "$REPO_DIR"
mkdir -p "$(dirname "$REPO_DIR")"

if [[ -n "${GH_TOKEN:-}" ]]; then
    CLONE_URL="https://x-access-token:${GH_TOKEN}@github.com/pixijs/pixijs.git"
else
    CLONE_URL="$PUBLIC_URL"
fi

GIT_TERMINAL_PROMPT=0 git clone --filter=blob:none "$CLONE_URL" "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
HUSKY=0 npm --prefix "$REPO_DIR" ci
npm --prefix "$REPO_DIR" run build:lib
rm -rf "$REPO_DIR/.git"
