#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
REPO_DIR="${REPO_DIR:-/workspace/sea-orm}"
PARENT_COMMIT="3d862d88536edf451259ac79e5d863fe519aa238"
export CARGO_HOME="${CARGO_HOME:-/workspace/.harbor-cargo}"
export RUSTUP_HOME="${RUSTUP_HOME:-/workspace/.harbor-rustup}"
export PATH="$CARGO_HOME/bin:$PATH"

rm -rf "$REPO_DIR"
git clone https://github.com/SeaQL/sea-orm.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$PARENT_COMMIT"
rm -rf "$REPO_DIR/.git"

TOOLCHAIN_BIN="$RUSTUP_HOME/toolchains/1.94.0-x86_64-unknown-linux-gnu/bin"
if [ ! -x "$TOOLCHAIN_BIN/cargo" ]; then
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs -o /tmp/rustup-init.sh
    sh /tmp/rustup-init.sh -y --no-modify-path --profile minimal --default-toolchain 1.94.0
fi
export PATH="$TOOLCHAIN_BIN:$PATH"
cd "$REPO_DIR"
cargo fetch
cargo build --lib --features mock
