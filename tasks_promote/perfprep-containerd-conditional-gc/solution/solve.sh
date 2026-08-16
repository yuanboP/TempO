#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REPO_DIR:-/workspace/containerd}"
patch -p1 < "$HERE/reference_careful.patch"
