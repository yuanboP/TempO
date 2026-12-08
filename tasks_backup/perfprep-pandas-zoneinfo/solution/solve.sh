#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app/pandas
patch -p1 < "$HERE/reference_careful.patch"
# Rebuild the Cython extension so the change takes effect (verifier also rebuilds).
. .venv/bin/activate
python -m pip install -e . --no-build-isolation
