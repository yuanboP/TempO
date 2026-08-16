#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY_URL="https://github.com/alpinejs/alpine.git"
readonly BASE_SHA="09cac020e39f297d90da2e9ab6d98458ed09f775"
readonly TARGET_DIR="${ALPINE_REPO:-/app}"
readonly CLONE_DIR="$(mktemp -d)"

cleanup() {
    rm -rf "$CLONE_DIR"
}
trap cleanup EXIT

git clone --filter=blob:none --no-checkout "$REPOSITORY_URL" "$CLONE_DIR"
git -C "$CLONE_DIR" checkout --detach "$BASE_SHA"
rm -rf "$CLONE_DIR/.git"

mkdir -p "$TARGET_DIR"
find "$TARGET_DIR" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$CLONE_DIR"/. "$TARGET_DIR"/

cd "$TARGET_DIR"
npm ci
npm run build
