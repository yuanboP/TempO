#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="${ZOD_REPO:-/root/zod}"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$REPO_DIR"
patch -p1 < "$HERE/reference_careful.patch"
