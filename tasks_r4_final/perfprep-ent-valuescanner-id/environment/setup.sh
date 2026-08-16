#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
REPO_DIR=/workspace/ent
TOOLS_DIR=/workspace/.tools
PARENT=d056659140fa66973dd3753fead00a35de868ca3
mkdir -p "$TOOLS_DIR"
if [ ! -x "$TOOLS_DIR/go/bin/go" ]; then
  curl -fsSLo /tmp/go1.24.0.tar.gz https://go.dev/dl/go1.24.0.linux-amd64.tar.gz
  rm -rf "$TOOLS_DIR/go"
  tar -C "$TOOLS_DIR" -xzf /tmp/go1.24.0.tar.gz
fi
export PATH="$TOOLS_DIR/go/bin:$PATH"
if [ -n "${HOME:-}" ] && [ -w "$HOME" ]; then
  touch "$HOME/.bashrc"
  grep -Fq '/workspace/.tools/go/bin' "$HOME/.bashrc" || printf '\nexport PATH=/workspace/.tools/go/bin:$PATH\n' >> "$HOME/.bashrc"
fi
rm -rf "$REPO_DIR"
git clone --filter=blob:none https://github.com/ent/ent.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach "$PARENT"
rm -rf .git
GOTOOLCHAIN=local go mod download
GOTOOLCHAIN=local go test ./entc/gen -run '^TestType$' -count=1
