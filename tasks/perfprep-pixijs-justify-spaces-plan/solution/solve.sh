#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${PIXIJS_REPO:-/workspace/pixijs}"
bash "$HERE/reference_careful.sh"
