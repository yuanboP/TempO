#!/usr/bin/env bash
set -euo pipefail

BEFORE_SHA='2509b648a4a88fb70588e7a4b94d1d8664f17123'
TARGET_DIR="${TARGET_DIR:-$PWD}"
CLONE_DIR="$(mktemp -d)"
trap 'rm -rf "$CLONE_DIR"' EXIT

command -v git >/dev/null
command -v node >/dev/null
command -v npm >/dev/null

git clone --no-checkout https://github.com/graphql-hive/graphql-modules.git "$CLONE_DIR/repo"
git -C "$CLONE_DIR/repo" checkout --detach "$BEFORE_SHA"
rm -rf "$CLONE_DIR/repo/.git"
mkdir -p "$TARGET_DIR"
cp -a "$CLONE_DIR/repo"/. "$TARGET_DIR"/

cd "$TARGET_DIR"
if [ "$(node --version)" != 'v10.15.3' ]; then
  echo 'setup requires Node.js v10.15.3' >&2
  exit 1
fi
YARN_PREFIX="$TARGET_DIR/.task-tooling"
npm install --prefix "$YARN_PREFIX" yarn@1.22.22 --no-audit --no-fund
export PATH="$YARN_PREFIX/node_modules/.bin:$PATH"
yarn install --frozen-lockfile
yarn build
yarn lint
yarn test
