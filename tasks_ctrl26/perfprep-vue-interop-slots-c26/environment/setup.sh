#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/vue-core}"
export REPO_DIR
rm -rf "$REPO_DIR"

if ! command -v git >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends git ca-certificates python3 make g++
  rm -rf /var/lib/apt/lists/*
fi

git clone https://github.com/vuejs/core.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach 30b2b998fdfa11d92f629f630edf6abffe6b4ce3

node <<'NODE'
const fs = require('node:fs')
const path = `${process.env.REPO_DIR}/packages/runtime-vapor/src/vdomInterop.ts`
let source = fs.readFileSync(path, 'utf8')
const start = source.indexOf('type InteropSlotCacheEntry = {')
const end = source.indexOf('\nfunction normalizeInteropDefaultSlot', start)
if (start < 0 || end < 0) throw new Error('unexpected interop slot source layout')
const naive = `function normalizeInteropSlot(
  rawSlot: Function,
  ctx: ComponentInternalInstance | null | undefined,
): Slot {
  const normalized = withCtx(
    (...args: any[]) => normalizeInteropSlotValue(rawSlot(...args)),
    ctx,
  ) as Slot
  ;(normalized as any)._c = false
  return normalized
}
`
source = source.slice(0, start) + naive + source.slice(end + 1)
fs.writeFileSync(path, source)
NODE

cd "$REPO_DIR"
PUPPETEER_SKIP_DOWNLOAD=1 corepack pnpm install --frozen-lockfile
corepack pnpm build runtime-vapor
rm -rf .git
