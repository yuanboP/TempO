#!/usr/bin/env bash
# Reference solution: apply the validated careful reference.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/bootstrap
git apply "$HERE/reference_careful.patch"
