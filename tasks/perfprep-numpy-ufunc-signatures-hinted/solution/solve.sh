#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app/numpy
patch -p1 < "$HERE/reference_careful.patch"
.venv/bin/python -m pip install -e . --no-build-isolation
