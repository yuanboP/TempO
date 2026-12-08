#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
target_dir="${TARGET_DIR:-/app/redis}"
git -C "$target_dir" apply "$HERE/reference_careful.py"
