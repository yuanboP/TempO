#!/usr/bin/env bash
# Reference solution: apply the validated careful reference.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app
git apply "$HERE/reference_careful.patch"
npm run build
