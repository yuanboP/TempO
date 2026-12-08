#!/bin/sh
set -eu

REPO_DIR=${REPO_DIR:-/workspace/gun}
BENCH_DIR=${BENCH_DIR:-/workspace/.benchmark}
BEFORE_SHA=08e239ee2dedcde25919ed67ed36ba4bc217a46c
mkdir -p "$BENCH_DIR" /tmp/gun-setup

# amark/gun is a public repo; on Modal the ENVIRONMENT phase has network, so fetch
# the pinned tarball by SHA over plain HTTPS (no gh/GH_TOKEN needed) just like the
# other perf-prep tasks. codeload serves any commit object directly.
rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
curl -fsSL "https://codeload.github.com/amark/gun/tar.gz/$BEFORE_SHA" -o /tmp/gun-setup/gun.tar.gz
tar -xzf /tmp/gun-setup/gun.tar.gz -C "$REPO_DIR" --strip-components=1
rm -rf "$REPO_DIR/.git"

if [ ! -x "$BENCH_DIR/node7/bin/node" ]; then
  curl -fsSLo /tmp/gun-setup/node7.tar.xz https://nodejs.org/dist/v7.9.0/node-v7.9.0-linux-x64.tar.xz
  mkdir -p "$BENCH_DIR/node7"
  tar -xJf /tmp/gun-setup/node7.tar.xz -C "$BENCH_DIR/node7" --strip-components=1
fi

cd "$REPO_DIR"
PATH="$BENCH_DIR/node7/bin:$PATH" npm install --ignore-scripts --no-optional --no-save \
  aws-sdk@2.80.0 formidable@1.1.1 ws@2.2.3 uws@0.14.1 express@4.15.2 \
  hapi@16.1.1 inert@4.2.0 ip@1.1.5 mocha@3.2.0 panic-manager@1.0.0 \
  panic-server@1.0.0 uglify-js@2.8.22
PATH="$BENCH_DIR/node7/bin:$PATH" npm test
PATH="$BENCH_DIR/node7/bin:$PATH" npm run unbuild

mkdir -p "$BENCH_DIR/playwright" "$BENCH_DIR/libs/debs" "$BENCH_DIR/libs/root"
cd "$BENCH_DIR/playwright"
[ -f package.json ] || npm init -y >/dev/null
npm install --silent playwright@1.55.0
npx playwright install chromium
cd "$BENCH_DIR/libs/debs"
apt download libglib2.0-0 libnspr4 libnss3 libdbus-1-3 libatk1.0-0 \
  libatk-bridge2.0-0 libatspi2.0-0 libxcomposite1 libxdamage1 libxfixes3 \
  libxrandr2 libgbm1 libxkbcommon0 libasound2 libxi6 libxrender1 libdrm2 \
  libwayland-server0
for package in ./*.deb; do dpkg-deb -x "$package" "$BENCH_DIR/libs/root"; done

rm -rf "$BENCH_DIR/node_modules"
ln -s "$BENCH_DIR/playwright/node_modules" "$BENCH_DIR/node_modules"
printf 'Prepared Gun %s in %s\n' "$BEFORE_SHA" "$REPO_DIR"
