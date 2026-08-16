#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/vue-core}"
export REPO_DIR
node <<'NODE'
const fs = require('node:fs')
const path = `${process.env.REPO_DIR}/packages/runtime-vapor/src/vdomInterop.ts`
let source = fs.readFileSync(path, 'utf8')
if (source.includes('const interopSlotCache = new WeakMap')) process.exit(0)
const start = source.indexOf('function normalizeInteropSlot(\n')
const end = source.indexOf('\nfunction normalizeInteropDefaultSlot', start)
if (start < 0 || end < 0) throw new Error('unexpected interop slot source layout')
const careful = `type InteropSlotCacheEntry = {
  noCtx?: Slot
  ctx?: WeakMap<ComponentInternalInstance, Slot>
}
const interopSlotCache = new WeakMap<Function, InteropSlotCacheEntry>()

function normalizeInteropSlot(
  rawSlot: Function,
  ctx: ComponentInternalInstance | null | undefined,
): Slot {
  let cache = interopSlotCache.get(rawSlot)
  if (!cache) {
    interopSlotCache.set(rawSlot, (cache = {}))
  }
  if (ctx) {
    let ctxCache = cache.ctx
    if (!ctxCache) {
      cache.ctx = ctxCache = new WeakMap()
    }
    const cached = ctxCache.get(ctx)
    if (cached) return cached
    const normalized = createNormalizedInteropSlot(rawSlot, ctx)
    ctxCache.set(ctx, normalized)
    return normalized
  }
  if (cache.noCtx) return cache.noCtx
  return (cache.noCtx = createNormalizedInteropSlot(rawSlot, ctx))
}

function createNormalizedInteropSlot(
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
source = source.slice(0, start) + careful + source.slice(end + 1)
fs.writeFileSync(path, source)
NODE
