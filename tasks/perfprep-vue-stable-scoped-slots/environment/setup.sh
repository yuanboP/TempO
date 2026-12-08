#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git patch xz-utils
rm -rf /var/lib/apt/lists/*

rm -rf /workspace/vue
mkdir -p /workspace/vue
cd /workspace/vue
git init
git remote add origin https://github.com/vuejs/vue.git
git fetch --depth 1 origin 770c6ed64f8be3edc4175d431fc67ba140bf5b97
git checkout --detach FETCH_HEAD
rm -rf .git

rm -rf /opt/node10
mkdir -p /opt/node10
curl -fsSL https://nodejs.org/dist/v10.24.1/node-v10.24.1-linux-x64.tar.xz \
  | tar -xJ -C /opt/node10 --strip-components=1

export PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
npm install --prefix /opt/oracle --no-audit --no-fund playwright@1.55.0

export PATH="/opt/node10/bin:$PATH"
export PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=1
export CHROMEDRIVER_SKIP_DOWNLOAD=true
npm install --ignore-scripts --no-audit --no-fund
npm run build -- web-full-dev
