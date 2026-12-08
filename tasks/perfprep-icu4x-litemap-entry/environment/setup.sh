#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/unicode-org/icu4x.git"
readonly BEFORE_SHA="cd165ff20158ab18d0eb7eaf2e95186c68c7d2f3"
readonly REPO_DIR="${REPO_DIR:-/workspace/icu4x}"

rm -rf "$REPO_DIR"
git clone --filter=blob:none --no-checkout --depth 1 "$REPO_URL" "$REPO_DIR"
if ! git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"; then
  git -C "$REPO_DIR" fetch --depth 1 origin "$BEFORE_SHA"
  git -C "$REPO_DIR" checkout --detach FETCH_HEAD
fi
test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain none
  export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
fi
rustup toolchain install 1.84.0 --profile minimal

cd "$REPO_DIR"
cargo +1.84.0 test --locked -p litemap --lib --no-run
