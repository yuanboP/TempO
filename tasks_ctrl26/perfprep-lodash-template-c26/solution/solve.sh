#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh patches lodash.js in REPO_DIR (default /workspace/lodash)
# and rebuilds with `npm run build:main`.
REPO_DIR="${REPO_DIR:-/workspace/lodash}" bash "$HERE/reference_careful.sh"
