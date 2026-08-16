#!/bin/bash
set -euo pipefail
export GH_TOKEN=
REPO_DIR="${REPO_DIR:-/workspace/arrow-rs}"
rm -rf "$REPO_DIR"
mkdir -p "$(dirname "$REPO_DIR")"
git clone --filter=blob:none https://github.com/apache/arrow-rs.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout e410cd09afd123fdca3362bb37221f3444fe523b
rm -rf .git

if ! command -v cargo >/dev/null 2>&1; then
  export RUSTUP_HOME=/opt/rustup
  export CARGO_HOME=/opt/cargo
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs |
    sh -s -- -y --profile minimal --default-toolchain 1.89.0
  ln -sf /opt/cargo/bin/cargo /usr/local/bin/cargo
  ln -sf /opt/cargo/bin/rustc /usr/local/bin/rustc
  ln -sf /opt/cargo/bin/rustup /usr/local/bin/rustup
fi
cargo fetch
