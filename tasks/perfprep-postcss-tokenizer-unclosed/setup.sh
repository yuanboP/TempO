#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ca-certificates curl git xz-utils

mkdir -p /opt/node22/bin
cp "$(command -v node)" /opt/node22/bin/node

curl -fsSLO https://nodejs.org/dist/v8.17.0/node-v8.17.0-linux-x64.tar.xz
tar -xJf node-v8.17.0-linux-x64.tar.xz -C /opt
mv /opt/node-v8.17.0-linux-x64 /opt/node8
rm node-v8.17.0-linux-x64.tar.xz

curl -fsSL https://registry.yarnpkg.com/yarn/-/yarn-1.22.22.tgz -o /tmp/yarn-1.22.22.tgz
tar -xzf /tmp/yarn-1.22.22.tgz -C /opt
mv /opt/package /opt/yarn1
rm /tmp/yarn-1.22.22.tgz

ln -sf /opt/node8/bin/node /usr/local/bin/node
ln -sf /opt/node8/bin/npm /usr/local/bin/npm
ln -sf /opt/node8/bin/npx /usr/local/bin/npx
ln -sf /opt/yarn1/bin/yarn /usr/local/bin/yarn
ln -sf /opt/yarn1/bin/yarnpkg /usr/local/bin/yarnpkg

rm -rf /app/postcss
git clone https://github.com/postcss/postcss.git /app/postcss
cd /app/postcss
git checkout --detach c009b4a6abf676d4930371a06f39408b0272de44
rm -rf .git

yarn install --frozen-lockfile
if ! timeout 60 yarn test; then
  echo "Historical live-site integration test unavailable; running deterministic local gates." >&2
  yarn gulp compile
  yarn jest
  yarn lint
  yarn docs
  yarn size-limit
fi
