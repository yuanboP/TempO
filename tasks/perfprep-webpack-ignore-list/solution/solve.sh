#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/webpack
REF="$HERE/reference_careful.sh"
if git apply --check "$REF" 2>/dev/null; then git apply "$REF";
else bash "$REF" 2>/dev/null || python3 "$REF"; fi
