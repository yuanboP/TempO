#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh patches packages/svelte/src/internal/client/reactivity/batch.js
# in the repo at $PWD (if it is the workspace) or REPO_DIR (default /app/svelte).
cd /app/svelte
REPO_DIR=/app/svelte bash "$HERE/reference_careful.sh"
