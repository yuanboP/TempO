#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="/workspace/repo/processor/lookupprocessor"
cd "$R" && (bash "$HERE/../solution/reference_naive.sh" || bash "$HERE/../solution/reference_naive.sh")
echo applied-naive
