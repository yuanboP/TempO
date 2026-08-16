#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/alpinejs/alpine.git"
readonly BEFORE_SHA="e363181057b3e71e5c03d2b88db576d5094be1c8"
readonly TARGET_DIR="${1:-/app}"

temporary_dir="$(mktemp -d)"
trap 'rm -rf "$temporary_dir"' EXIT

git clone --filter=blob:none --no-checkout "$REPO_URL" "$temporary_dir/alpine"
git -C "$temporary_dir/alpine" checkout --detach "$BEFORE_SHA"
rm -rf "$temporary_dir/alpine/.git"

mkdir -p "$TARGET_DIR"
if [ -n "$(find "$TARGET_DIR" -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null)" ]; then
    echo "Target directory must be empty: $TARGET_DIR" >&2
    exit 1
fi
cp -a "$temporary_dir/alpine/." "$TARGET_DIR/"

cd "$TARGET_DIR"
CYPRESS_INSTALL_BINARY=0 npm ci
npm run build
