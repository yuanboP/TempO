#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY_URL="https://github.com/yarnpkg/berry.git"
readonly BEFORE_SHA="9a1ec1ab8d670f5913a3b91fc51c3af3ac0e981a"
readonly TARGET_DIR="${1:-/workspace/berry}"

rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"

git -C "$TARGET_DIR" init --quiet
git -C "$TARGET_DIR" remote add origin "$REPOSITORY_URL"
git -C "$TARGET_DIR" fetch --quiet --depth=1 origin "$BEFORE_SHA"
git -C "$TARGET_DIR" checkout --quiet --detach FETCH_HEAD

if [[ "$(git -C "$TARGET_DIR" rev-parse HEAD)" != "$BEFORE_SHA" ]]; then
  echo "setup failed: checkout does not match requested baseline" >&2
  exit 1
fi

rm -rf "$TARGET_DIR/.git"

cd "$TARGET_DIR"
node scripts/run-yarn.js install --immutable
node scripts/run-yarn.js build:cli --no-git-hash

test -f packages/yarnpkg-cli/bundles/yarn.js
