#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REPO_DIR:-/workspace/sphinx}"
git apply "$HERE/reference_careful.py"
