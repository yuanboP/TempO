#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="/workspace/repo"
cd "$R" && (bash "$HERE/../solution/reference_careful.swift" || git apply "$HERE/../solution/reference_careful.swift" 2>/dev/null || patch -p1 < "$HERE/../solution/reference_careful.swift" 2>/dev/null || true)
echo applied-careful
