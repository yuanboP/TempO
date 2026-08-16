#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh applies the embedded patch with `git apply` inside
# REPO_DIR (default /app).
REPO_DIR="${REPO_DIR:-/app}" bash "$HERE/reference_careful.sh"
