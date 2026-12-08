#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/react}"
BEFORE_SHA="8b4c54c00f5c047a72a4cecc2689196786c3e5ff"

if command -v apt-get >/dev/null 2>&1; then
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y git curl ca-certificates openjdk-17-jre-headless
fi

node_major="$(node -p 'process.versions.node.split(".")[0]')"
if [[ "$node_major" != "18" && "$node_major" != "20" ]]; then
  tools_dir="/workspace/.perfprep-tools"
  mkdir -p "$tools_dir/node"
  curl -fsSL https://nodejs.org/dist/v20.19.4/node-v20.19.4-linux-x64.tar.xz \
    | tar -xJ --strip-components=1 -C "$tools_dir/node"
  export PATH="$tools_dir/node/bin:$PATH"
fi

corepack enable
corepack prepare yarn@1.22.22 --activate

rm -rf "$REPO_DIR"
git init "$REPO_DIR"
git -C "$REPO_DIR" remote add origin https://github.com/facebook/react.git
git -C "$REPO_DIR" fetch --depth=1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cat > "$REPO_DIR/.perfprep-env" <<ENV
export PATH="$(dirname "$(command -v node)"):\$PATH"
ENV

cd "$REPO_DIR"
yarn install --frozen-lockfile
yarn test ReactSuspenseWithNoopRenderer --runInBand
yarn build react/index react-dom/index react-dom/client scheduler --type=NODE_DEV
