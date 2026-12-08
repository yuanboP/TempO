#!/usr/bin/env bash
set -euo pipefail

REPO=/workspace/material-ui
SHA=709d92492573930ed07490374f5a9c593fa37b89
SHIMS=/workspace/.corepack-bin

rm -rf "$REPO" "$SHIMS"
mkdir -p "$SHIMS"
corepack prepare pnpm@10.33.0 --activate
corepack enable --install-directory "$SHIMS"
export PATH="$SHIMS:$PATH"

git clone --filter=blob:none --no-checkout https://github.com/mui/material-ui.git "$REPO"
git -C "$REPO" checkout --detach "$SHA"
rm -rf "$REPO/.git"

cd "$REPO"
pnpm install --frozen-lockfile
pnpm build
