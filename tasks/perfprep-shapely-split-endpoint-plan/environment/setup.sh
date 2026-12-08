#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=/workspace/shapely
BEFORE_SHA=9807ec9857b0458019e6c0dde99c445e83878509

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  build-essential ca-certificates git libgeos-dev
rm -rf /var/lib/apt/lists/*

# Shapely 1.x's linux loader calls ctypes find_library('libgeos_c'), and Python
# 3.9's _findLib_gcc mis-parses gcc's linker trace into a nonexistent
# 'liblibgeos_c.a', raising before Shapely's fallbacks run. Give gcc a real
# 'liblibgeos_c.so' to resolve so find_library returns the soname instead.
GEOS_C=$(ldconfig -p | awk '/libgeos_c\.so\.1/{print $NF; exit}')
if [ -n "$GEOS_C" ]; then
  ln -sf "$GEOS_C" "$(dirname "$GEOS_C")/liblibgeos_c.so"
fi

rm -rf "$REPO_DIR"
mkdir -p "$(dirname "$REPO_DIR")"
git clone --filter=blob:none --no-checkout https://github.com/shapely/shapely.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

python3.9 -m venv "$REPO_DIR/.venv"
"$REPO_DIR/.venv/bin/python" -m pip install \
  'pip<24' 'setuptools<60' wheel 'pytest<7'
"$REPO_DIR/.venv/bin/python" -m pip install -e "$REPO_DIR"

cd "$REPO_DIR"
.venv/bin/python -m pytest tests/test_split.py --without-speedups -q
