#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/msal-js}"
BEFORE_SHA="efc1ae6546402de6cff2daf8629e0cb070a2c493"

if [[ "$(node -p 'process.versions.node.split(`.`)[0]')" != "20" ]]; then
  echo "Node.js 20 LTS is required" >&2
  exit 1
fi

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/AzureAD/microsoft-authentication-library-for-js.git
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
npm ci
npm run build:all --workspace=@azure/msal-browser
