#!/usr/bin/env bash
set -euo pipefail

repo_dir="${1:-/workspace/actix-web}"
parent_commit="cf2b097de6b36ffc6a169cf1784647a70cff4bf7"

if ! command -v cargo >/dev/null 2>&1; then
  export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
  export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
    | sh -s -- -y --profile minimal --default-toolchain 1.88.0
  export PATH="$CARGO_HOME/bin:$PATH"
fi

rm -rf "$repo_dir"
git clone https://github.com/actix/actix-web.git "$repo_dir"
git -C "$repo_dir" checkout --detach "$parent_commit"
rm -rf "$repo_dir/.git"

cd "$repo_dir"
cargo fetch --locked
cargo check --locked -p actix-web --lib --no-default-features
