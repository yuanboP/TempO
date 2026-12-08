#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git xz-utils python3
rm -rf /var/lib/apt/lists/*

NODE_VERSION=24.4.1
NODE_DIR="/opt/node-v${NODE_VERSION}-linux-x64"
if [[ ! -x "${NODE_DIR}/bin/node" ]]; then
    curl -fsSLo /tmp/node.tar.xz "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz"
    tar -xJf /tmp/node.tar.xz -C /opt
    rm /tmp/node.tar.xz
fi
for binary in node npm npx corepack; do
    ln -sf "${NODE_DIR}/bin/${binary}" "/usr/local/bin/${binary}"
done
npm install --global npm@8

REPO_DIR="${PIXIJS_REPO:-/workspace/pixijs}"
rm -rf "${REPO_DIR}"
git clone --filter=blob:none --no-checkout https://github.com/pixijs/pixijs.git "${REPO_DIR}"
cd "${REPO_DIR}"
git checkout --detach 06f0eae706c4219a7bfe9784ccea55fb3531395b
rm -rf .git

npm ci

ORACLE_DEPS="${PIXIJS_ORACLE_DEPS:-/opt/pixi-oracle}"
mkdir -p "${ORACLE_DEPS}"
printf '%s\n' '{"name":"pixi-oracle-deps","private":true}' > "${ORACLE_DEPS}/package.json"
npm install --prefix "${ORACLE_DEPS}" --ignore-scripts @napi-rs/canvas@0.1.73

npm run build:lib
