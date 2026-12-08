#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential \
    gfortran \
    git \
    libblas-dev \
    liblapack-dev \
    libopenblas-dev \
    pkg-config \
    python3 \
    python3-dev \
    python3-venv
rm -rf /var/lib/apt/lists/*

REPO=/app/numpy
rm -rf "$REPO"
git clone --filter=blob:none --no-checkout https://github.com/numpy/numpy.git "$REPO"
cd "$REPO"
git checkout --detach c83c349d20ca009743b72d1cf4618a89d3c7dfdb
git submodule update --init --recursive
find "$REPO" -name .git -prune -exec rm -rf {} +

python3 -m venv .venv
. .venv/bin/activate
python -m pip install -U pip
python -m pip install \
    -r requirements/build_requirements.txt \
    -r requirements/test_requirements.txt
python -m pip install -e . --no-build-isolation
