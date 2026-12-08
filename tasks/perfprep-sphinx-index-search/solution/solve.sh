#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/sphinx
REF="$HERE/reference_careful.patch"
if git apply --check "$REF" 2>/dev/null; then git apply "$REF";
else bash "$REF" 2>/dev/null || python3 "$REF"; fi
