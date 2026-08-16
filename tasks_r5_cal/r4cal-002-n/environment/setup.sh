#!/bin/bash
set -euo pipefail
REPO_URL="https://github.com/clap-rs/clap.git"
PARENT="1565a3cbb411dedc410154fca0de7ec445fcdb08"
git clone --filter=blob:none "$REPO_URL" /app
git -C /app checkout --detach "$PARENT"
cd /app
cargo fetch --locked
cargo test -p clap_complete --features unstable-dynamic --no-run --locked
rm -rf /app/.git
