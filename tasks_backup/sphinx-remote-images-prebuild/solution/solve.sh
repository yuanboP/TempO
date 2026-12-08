#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${REPO_DIR:-/app}"
# reference_careful.patch is a `git diff` (a/… b/…) tree diff; strip the leading
# a/ | b/ component with -p1.
patch -p1 < "$HERE/reference_careful.patch"
