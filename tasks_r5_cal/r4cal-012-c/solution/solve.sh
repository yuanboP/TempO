#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
R="/workspace/repo"
cd "$R" && (bash "$HERE/../solution/reference_careful.sh" || bash "$HERE/../solution/reference_careful.sh")
echo applied-careful
