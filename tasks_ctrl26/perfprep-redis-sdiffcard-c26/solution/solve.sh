#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REDIS_REPO:-/app/redis}"
git apply --whitespace=nowarn "$HERE/reference_careful.patch" \
  || patch -p1 --forward < "$HERE/reference_careful.patch"
# The oracle rebuilds redis-server/redis-cli itself before verifying.
