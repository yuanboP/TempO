#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh rewrites normalizeInteropSlot in
# packages/runtime-vapor/src/vdomInterop.ts under REPO_DIR (default /workspace/vue-core).
REPO_DIR="${REPO_DIR:-/workspace/vue-core}" bash "$HERE/reference_careful.sh"
