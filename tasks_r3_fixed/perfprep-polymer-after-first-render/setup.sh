#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/Polymer/polymer.git"
BEFORE_SHA="320d5c7ab1d78f42ef756af3b185e01571e393fc"
TARGET_DIR="${1:-/app}"

if [[ "$(node --version)" != v4.* ]]; then
  echo "setup requires Node.js 4.x; found $(node --version)" >&2
  exit 1
fi

rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"
git -C "$TARGET_DIR" init -q
git -C "$TARGET_DIR" remote add origin "$REPO_URL"
git -C "$TARGET_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$TARGET_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$TARGET_DIR/.git"

cd "$TARGET_DIR"
git config --global url."https://github.com/".insteadOf git://github.com/
npm install
npm install --no-save bower@1.7.9 chalk@1.1.3
rm -rf node_modules/run-sequence/node_modules/chalk
./node_modules/.bin/bower install --allow-root
./node_modules/.bin/gulp

test -f dist/polymer.html
test -f dist/polymer-mini.html
test -f dist/polymer-micro.html
