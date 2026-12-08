#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${CROSSPLANE_REPO:-/workspace/crossplane}"
# reference_careful.patch is a `diff -ruN baseline/ source/` tree diff; strip the
# leading baseline/ | source/ component with -p1.
patch -p1 < "$HERE/reference_careful.patch"
