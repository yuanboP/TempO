#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=/workspace/elysia
BUN_DIR=/workspace/.local/bin
BUN_VERSION=1.3.14
BUN="$BUN_DIR/bun"
export PATH="$BUN_DIR:$PATH"

rm -rf "$REPO_DIR" /tmp/bun-download
mkdir -p /tmp/bun-download "$BUN_DIR"

curl -fsSL "https://github.com/oven-sh/bun/releases/download/bun-v${BUN_VERSION}/bun-linux-x64.zip" \
  -o /tmp/bun-download/bun.zip
python3 - <<'PY'
import zipfile

with zipfile.ZipFile('/tmp/bun-download/bun.zip') as archive:
    archive.extractall('/tmp/bun-download')
PY
install -m 0755 /tmp/bun-download/bun-linux-x64/bun "$BUN"

git clone https://github.com/elysiajs/elysia.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach 07b449a3a3510fb6b707823eacef704a3898d3a1
rm -rf .git
"$BUN" install --frozen-lockfile
"$BUN" run build
