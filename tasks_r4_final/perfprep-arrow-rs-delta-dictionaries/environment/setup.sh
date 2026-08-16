#!/bin/bash
set -euo pipefail

export GH_TOKEN=
export RUSTUP_HOME=/workspace/.harbor-rustup
export CARGO_HOME=/workspace/.harbor-cargo
export PATH="$CARGO_HOME/bin:$PATH"
export RUSTUP_TOOLCHAIN=1.89.0

REPO_DIR="${REPO_DIR:-/workspace/arrow-rs}"
rm -rf "$REPO_DIR"
mkdir -p "$(dirname "$REPO_DIR")"
git clone --filter=blob:none https://github.com/apache/arrow-rs.git "$REPO_DIR"
git -C "$REPO_DIR" checkout e410cd09afd123fdca3362bb37221f3444fe523b
rm -rf "$REPO_DIR/.git"

if [ ! -x "$CARGO_HOME/bin/rustup" ]; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs |
    sh -s -- -y --profile minimal --default-toolchain none
fi

rustup toolchain install 1.89.0 --profile minimal --component rustfmt --component clippy
rustup default 1.89.0
if [ -w /usr/local/bin ]; then
  ln -sf "$CARGO_HOME/bin/cargo" /usr/local/bin/cargo
  ln -sf "$CARGO_HOME/bin/rustc" /usr/local/bin/rustc
  ln -sf "$CARGO_HOME/bin/rustup" /usr/local/bin/rustup
fi

cd "$REPO_DIR"
cargo fetch
cargo test --offline -p arrow-ipc --no-run
