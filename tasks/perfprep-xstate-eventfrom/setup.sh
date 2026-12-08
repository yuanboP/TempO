#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="${REPO_DIR:-/workspace/xstate}"
BEFORE_SHA="548a1aa13fd71f64b7cc56eafbea3785dabd00d5"
rm -rf "$REPO_DIR"
git clone https://github.com/statelyai/xstate.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"
cd "$REPO_DIR"
export PYTHON="${PYTHON:-/usr/bin/python3}"
node_major="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || true)"
if [[ "$node_major" != "14" && "$node_major" != "16" ]]; then
  node_version="16.20.2"
  curl -fsSLo /tmp/node.tar.xz "https://nodejs.org/dist/v${node_version}/node-v${node_version}-linux-x64.tar.xz"
  rm -rf /opt/node16
  mkdir -p /opt/node16
  tar -xJf /tmp/node.tar.xz -C /opt/node16 --strip-components=1
  ln -sf /opt/node16/bin/node /usr/local/bin/node
  ln -sf /opt/node16/bin/npm /usr/local/bin/npm
  ln -sf /opt/node16/bin/npx /usr/local/bin/npx
  hash -r
fi
for python in /usr/bin/python3.11 /usr/bin/python3.10 /usr/bin/python3; do
  if [[ -x "$python" ]] && "$python" -c 'import distutils' >/dev/null 2>&1; then
    export PYTHON="$python"
    break
  fi
done
if ! command -v yarn >/dev/null 2>&1 || [[ "$(yarn --version)" != 1.22.* ]]; then
  npm install --global yarn@1.22.22
fi
yarn install --frozen-lockfile
yarn build
yarn test packages/core/test/typeHelpers.test.ts --runInBand
