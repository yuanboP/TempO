#!/usr/bin/env bash
set -euo pipefail

REPOSITORY_URL="https://github.com/strawberry-graphql/strawberry.git"
BASE_COMMIT="758cd0b052190a3930ed18ff76778300bf409803"
TARGET_DIR="/workspace/strawberry"

mkdir -p /workspace
rm -rf "$TARGET_DIR"
git clone --filter=blob:none --no-checkout "$REPOSITORY_URL" "$TARGET_DIR"
git -C "$TARGET_DIR" fetch --depth=1 origin "$BASE_COMMIT"
git -C "$TARGET_DIR" checkout --detach "$BASE_COMMIT"
rm -rf "$TARGET_DIR/.git"
python -m pip install --no-cache-dir -e "$TARGET_DIR[cli]"
