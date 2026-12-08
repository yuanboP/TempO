#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/webpack
WEBPACK_REPO=/workspace/webpack bash "$HERE/reference_careful.sh"
