#!/usr/bin/env bash
set -euo pipefail

repo=/workspace/prettier
rm -rf "$repo"
git clone --filter=blob:none https://github.com/prettier/prettier.git "$repo"
cd "$repo"
git checkout --detach 0ec06c1cc2a17dec7505c58774b6660eb81424a6
rm -rf .git
corepack enable 2>/dev/null || true
corepack yarn install --immutable
corepack yarn build
