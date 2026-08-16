#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${PIXI_REPO:-/workspace/pixijs}"
git apply --whitespace=nowarn "$HERE/reference_careful.patch"
