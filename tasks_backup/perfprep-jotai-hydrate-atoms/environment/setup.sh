#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR=${1:-/workspace/jotai}
BEFORE_SHA=59d261308cc2086a1f3084cf8fcc0ce793e017da

if [[ $(node -p "process.versions.node.split('.')[0]") != 14 ]]; then
  echo "Node.js 14.x is required" >&2
  exit 1
fi

rm -rf "$TARGET_DIR"
mkdir -p "$(dirname "$TARGET_DIR")"
git clone --filter=blob:none --no-checkout https://github.com/pmndrs/jotai.git "$TARGET_DIR"
git -C "$TARGET_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$TARGET_DIR/.git"

# node:14 ships a bundled yarn symlink; --force overwrites it instead of EEXIST.
npm install --global --force yarn@1.22.22
cd "$TARGET_DIR"
yarn install --frozen-lockfile
# Warm the baseline test/build caches. Baseline (pre-task) suite is expected to
# pass; keep it non-fatal so an environment-sensitive flake never aborts image
# provisioning (the oracle performs its own functional checks at grade time).
yarn test --runInBand || echo "warn: baseline jest reported failures (ignored during provisioning)"
yarn build
