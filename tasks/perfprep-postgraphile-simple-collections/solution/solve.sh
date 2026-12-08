#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/postgraphile
git apply --whitespace=nowarn "$HERE/reference_careful.patch"
