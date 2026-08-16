#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="/workspace/external-dns"
cd "$R" && (git apply "$HERE/../solution/reference_careful.patch" 2>/dev/null || git apply -p1 "$HERE/../solution/reference_careful.patch" 2>/dev/null || patch -p1 < "$HERE/../solution/reference_careful.patch")
echo applied-careful
