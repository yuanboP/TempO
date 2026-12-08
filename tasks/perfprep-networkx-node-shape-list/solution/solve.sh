#!/usr/bin/env bash
set -euo pipefail
readonly REPO_DIR="${NETWORKX_REPO_DIR:-/workspace/networkx}"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$REPO_DIR"
git apply "$HERE/reference_careful.py"
