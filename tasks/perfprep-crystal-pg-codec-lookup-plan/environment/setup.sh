#!/usr/bin/env bash
set -euo pipefail

repo_dir="${TASK_REPO_DIR:-/workspace/crystal}"
before_sha="496a21bb66c3d45f39222ab02ec78eefa369dc10"

rm -rf "$repo_dir"
git clone https://github.com/graphile/crystal.git "$repo_dir"
git -C "$repo_dir" checkout --detach "$before_sha"
rm -rf "$repo_dir/.git"

cd "$repo_dir"
corepack yarn --immutable
corepack yarn build

test "$(node --version | cut -d. -f1)" = "v22"
test "$(corepack yarn --version)" = "4.12.0"
