#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/networkx/networkx.git"
BEFORE_SHA="14daaae71c1e85a29c33d37ee097925cb4fa3dea"
WORKSPACE="${WORKSPACE:-/workspace}"
REPO_DIR="${REPO_DIR:-$WORKSPACE/networkx}"
PYTHON_PREFIX="${PYTHON_PREFIX:-$WORKSPACE/.python2.7}"
BUILD_ROOT="${BUILD_ROOT:-/tmp/networkx-task-setup}"

rm -rf "$BUILD_ROOT"
mkdir -p "$BUILD_ROOT" "$WORKSPACE"

if [ ! -x "$PYTHON_PREFIX/bin/python" ]; then
  curl -fsSL \
    "https://repo.anaconda.com/miniconda/Miniconda2-py27_4.8.3-Linux-x86_64.sh" \
    -o "$BUILD_ROOT/miniconda2.sh"
  bash "$BUILD_ROOT/miniconda2.sh" -b -p "$PYTHON_PREFIX"
fi
if [ ! -e "$PYTHON_PREFIX/bin/python2.7" ]; then
  ln -s "python" "$PYTHON_PREFIX/bin/python2.7"
fi
PYTHON2="$PYTHON_PREFIX/bin/python2.7"

curl -fsSL "https://files.pythonhosted.org/packages/source/n/nose/nose-1.3.7.tar.gz" \
  -o "$BUILD_ROOT/nose-1.3.7.tar.gz"
"$PYTHON2" -m pip install --disable-pip-version-check --no-index \
  "$BUILD_ROOT/nose-1.3.7.tar.gz"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin "$REPO_URL"
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
"$PYTHON2" setup.py build
"$PYTHON2" setup_egg.py nosetests
"$PYTHON_PREFIX/bin/nosetests" networkx/algorithms/shortest_paths/tests/test_weighted.py
rm -rf "$BUILD_ROOT"
