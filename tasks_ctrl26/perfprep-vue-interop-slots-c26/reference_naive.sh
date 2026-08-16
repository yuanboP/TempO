#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/vue-core}"
export REPO_DIR
node <<'NODE'
const fs = require('node:fs')
const path = `${process.env.REPO_DIR}/packages/runtime-vapor/src/vdomInterop.ts`
let source = fs.readFileSync(path, 'utf8')
const cachedStart = source.indexOf('type InteropSlotCacheEntry = {')
if (cachedStart >= 0) {
  const end = source.indexOf('\nfunction normalizeInteropDefaultSlot', cachedStart)
  if (end < 0) throw new Error('unexpected interop slot source layout')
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
  source = source.slice(0, cachedStart) + naive + source.slice(end + 1)
  fs.writeFileSync(path, source)
}
NODE
