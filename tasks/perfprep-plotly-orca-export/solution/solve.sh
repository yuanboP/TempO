#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="${PLOTLY_REPO:-/root/plotly.py}"
bash "$HERE/reference_careful.sh" "$REPO"
