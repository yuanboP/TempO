#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="/workspace"
cd "$R" && (python3 "$HERE/../solution/reference_naive.py" || python "$HERE/../solution/reference_naive.py")
echo applied-naive
