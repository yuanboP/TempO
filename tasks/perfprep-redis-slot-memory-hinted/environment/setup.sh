#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential ca-certificates git pkg-config python3 tcl8.6 tclx

rm -rf /workspace/redis
git clone --filter=blob:none https://github.com/redis/redis.git /workspace/redis
cd /workspace/redis
git checkout --detach 090ca801eab073376af0acb8750a1fc49604cbae
rm -rf .git

make distclean || true
make -j"$(nproc)"
