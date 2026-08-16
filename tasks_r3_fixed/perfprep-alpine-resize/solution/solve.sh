#!/usr/bin/env bash
# Reference solution: apply the validated careful reference.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
export ALPINE_REPO=/app
bash "$HERE/reference_careful.sh"
