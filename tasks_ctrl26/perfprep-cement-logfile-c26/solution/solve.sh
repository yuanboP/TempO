#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${CEMENT_REPO:-/workspace/cement}"
git apply --whitespace=nowarn "$HERE/reference_careful.patch" \
  || patch -p1 --forward < "$HERE/reference_careful.patch"
