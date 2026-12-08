#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REQWEST_REPO_DIR:-/workspace/reqwest}"
BASELINE_DIR="${REQWEST_BASELINE_DIR:-/opt/reqwest-baseline}"
SHA="8a2174f8a4259691b5ca0a16778427127f61373a"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl git build-essential pkg-config libssl-dev python3
rm -rf /var/lib/apt/lists/*

if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable
fi
export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
rustup toolchain install 1.63.0 --profile minimal
rustup toolchain install stable --profile minimal

rm -rf "$REPO_DIR" "$BASELINE_DIR"
git clone --filter=blob:none --no-checkout https://github.com/seanmonstar/reqwest.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$SHA"
rm -rf "$REPO_DIR/.git"

mkdir -p "$(dirname "$BASELINE_DIR")"
cp -a "$REPO_DIR" "$BASELINE_DIR"
python3 - "$BASELINE_DIR/Cargo.toml" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
text = text.replace('name = "reqwest"', 'name = "reqwest-baseline"', 1)
text = text.replace('[features]\n', '[lib]\nname = "reqwest"\n\n[features]\n', 1)
path.write_text(text)
PY

mkdir -p "$REPO_DIR/.cargo" "$BASELINE_DIR/.cargo"
cat > "$REPO_DIR/.cargo/config.toml" <<'CFG'
[resolver]
incompatible-rust-versions = "fallback"
CFG
cp "$REPO_DIR/.cargo/config.toml" "$BASELINE_DIR/.cargo/config.toml"

cd "$REPO_DIR"
cargo +stable generate-lockfile
cargo +stable fetch --locked

# Cache all dependencies used by the offline verifier and likely solutions.
rm -rf /tmp/reqwest-oracle-prefetch
mkdir -p /tmp/reqwest-oracle-prefetch/src
cat > /tmp/reqwest-oracle-prefetch/Cargo.toml <<'TOML'
[package]
name = "reqwest-oracle-prefetch"
version = "0.0.0"
edition = "2021"

[dependencies]
tokio = { version = "1", features = ["macros", "rt", "net", "io-util", "time", "sync"] }
tower = { version = "=0.5.2", features = ["util", "timeout", "limit"] }
futures-util = "0.3"
TOML
printf 'fn main() {}\n' > /tmp/reqwest-oracle-prefetch/src/main.rs
cargo +stable fetch --manifest-path /tmp/reqwest-oracle-prefetch/Cargo.toml
rm -rf /tmp/reqwest-oracle-prefetch

# Run the declared baseline commands first. If Cargo 1.63 cannot consume the
# modern sparse registry cache, fall back to stable without failing setup.
# NOTE: reqwest's proxy tests (lib `proxy::tests` and the `tests/proxy.rs`
# integration target) are non-hermetic -- they read the process-global NO_PROXY
# (which this wrapper forces to '*' for offline mode) and perform live DNS
# lookups, so they fail inside a sandboxed build. The baseline test run is only a
# sanity gate; the build gate is kept STRICT (must compile), but baseline test
# failures are tolerated so provisioning is not blocked by these env-sensitive
# upstream tests.
if env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY NO_PROXY='*' \
    cargo +1.63.0 build --locked --offline && \
   env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY NO_PROXY='*' \
    cargo +1.63.0 test --locked --offline --lib --tests -- --skip proxy; then
  echo "baseline validated with Rust 1.63.0"
else
  echo "Rust 1.63 registry compatibility unavailable; validating with stable" >&2
  env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY NO_PROXY='*' cargo +stable build --locked
  env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY NO_PROXY='*' \
    cargo +stable test --locked --lib --tests -- --skip proxy \
    || echo "baseline test failures ignored (non-hermetic proxy/dns tests)" >&2
fi

find "$REPO_DIR" "$BASELINE_DIR" -type d -name target -prune -exec rm -rf {} +
