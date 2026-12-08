#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${ICU4X_REPO:-/workspace/icu4x}"
BEFORE_SHA="51836a8aefe1d0166bb9faec14ef113c98be79b5"

rm -rf "$REPO_DIR"
mkdir -p "$(dirname "$REPO_DIR")"
git init "$REPO_DIR"
git -C "$REPO_DIR" remote add origin https://github.com/unicode-org/icu4x.git
git -C "$REPO_DIR" fetch --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain none
  export PATH="$HOME/.cargo/bin:$PATH"
fi
rustup toolchain install 1.92 --profile minimal
cd "$REPO_DIR"
cargo fetch --locked
cargo test -p icu_collections --lib --all-features --no-run
cargo test -p icu_properties --lib --all-features --no-run
cargo check -p icu_capi --features properties
