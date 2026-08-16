#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "${SHAPELY_REPO:-/app/shapely}"
git apply --whitespace=nowarn "$HERE/reference_careful.patch" \
  || patch -p1 --forward < "$HERE/reference_careful.patch"
# Rebuild the C extension in place (editable install imports from the source
# tree). No network needed: setuptools/Cython/numpy are already installed.
export GEOS_CONFIG=/opt/geos/bin/geos-config
export LD_LIBRARY_PATH="/opt/geos/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python3 setup.py build_ext --inplace
