#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git xz-utils
rm -rf /var/lib/apt/lists/*

node_version="14.21.3"
curl -fsSL "https://nodejs.org/dist/v${node_version}/node-v${node_version}-linux-x64.tar.xz" \
  | tar -xJ -C /usr/local --strip-components=1
npm install --global yarn@1.22.22

rm -rf /root/zod
git clone https://github.com/colinhacks/zod.git /root/zod
cd /root/zod
git checkout cc8ad1981ba580d1250520fde8878073d4b7d40a
rm -rf .git

HUSKY_SKIP_INSTALL=1 yarn install --frozen-lockfile
yarn build
yarn test --runInBand
