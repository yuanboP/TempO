#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    ca-certificates git \
    libegl1 libegl-mesa0 libgl1 libgl1-mesa-dri libglx0 \
    libfontconfig1 libfreetype6 fonts-dejavu-core
rm -rf /var/lib/apt/lists/*

python3 -m pip install --no-cache-dir flit_core pytest

rm -rf /workspace/pyglet
git clone --filter=blob:none https://github.com/pyglet/pyglet.git /workspace/pyglet
git -C /workspace/pyglet checkout --detach 14997c293fd20651604b992327e2a0a19f64a7ba
rm -rf /workspace/pyglet/.git

cd /workspace/pyglet
python3 -m pip install --no-cache-dir -e .
