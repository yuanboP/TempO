#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
ROOT="${FARADAY_ROOT:-/workspace/faraday}"
PARENT_COMMIT="3efc0a89825da053e7beb85b9b264f424df0e893"

rm -rf "$ROOT"
git clone https://github.com/lostisland/faraday.git "$ROOT"
git -C "$ROOT" checkout --detach "$PARENT_COMMIT"
rm -rf "$ROOT/.git"
cd "$ROOT"
bundle config set path vendor/bundle
bundle install --jobs 2 --retry 3
