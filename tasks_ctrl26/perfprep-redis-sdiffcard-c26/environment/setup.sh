#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential ca-certificates git pkg-config python3 tcl
rm -rf /var/lib/apt/lists/*

repo=/app/redis
rm -rf "$repo"
mkdir -p "$repo"
git -C "$repo" init -q
git -C "$repo" remote add origin https://github.com/redis/redis.git
git -C "$repo" fetch -q --depth=1 origin 62d787a033899a52e07bad631395c0037f0cd5f3
git -C "$repo" checkout -q --detach FETCH_HEAD
rm -rf "$repo/.git"

jobs=$(nproc)
if (( jobs > 8 )); then jobs=8; fi
make -C "$repo" -j"$jobs" BUILD_TLS=no MALLOC=libc redis-server redis-cli
