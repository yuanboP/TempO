#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/koa}"
TOOLS_DIR="${TOOLS_DIR:-/workspace/.tools}"
NODE_VERSION="v8.17.0"
NODE_DIR="$TOOLS_DIR/node-$NODE_VERSION-linux-x64"

rm -rf "$REPO_DIR"
mkdir -p "$TOOLS_DIR"

git clone https://github.com/koajs/koa.git "$REPO_DIR"
git -C "$REPO_DIR" checkout 012587889d67464316ada42eeb525367756075be
rm -rf "$REPO_DIR/.git"

if [ ! -x "$NODE_DIR/bin/node" ]; then
  curl -fsSL "https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-linux-x64.tar.xz" \
    | tar -xJ -C "$TOOLS_DIR"
fi

export PATH="$NODE_DIR/bin:$PATH"
cd "$REPO_DIR"
npm install --no-audit --no-fund

cat > "$REPO_DIR/.node8-env" <<ENV
export PATH="$NODE_DIR/bin:\$PATH"
ENV
