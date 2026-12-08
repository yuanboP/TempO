#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REPO_DIR:-/workspace/cowboy}"
# The environment ships git but not the GNU `patch` binary, so fall back to
# `git apply` (which works even without a .git directory) when patch is absent.
if command -v patch >/dev/null 2>&1; then
    patch -p1 --forward < "$HERE/reference_careful.patch"
else
    git apply "$HERE/reference_careful.patch"
fi
