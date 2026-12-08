#!/usr/bin/env bash
set -euo pipefail

readonly REPO_DIR="${IBIS_REPO:-/workspace/ibis}"
readonly HERE="$(cd "$(dirname "$0")" && pwd)"

cd "$REPO_DIR"
git apply "$HERE/reference_careful.py"
