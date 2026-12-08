#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REDIS_ROOT:-/workspace/redis}"
patch -p1 --forward < "$HERE/reference_careful.patch"
make -j"$(nproc)"
