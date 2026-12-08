#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential ca-certificates git python3 tcl
rm -rf /var/lib/apt/lists/*

repo_dir="${REDIS_REPO_DIR:-/workspace/redis}"
rm -rf "$repo_dir"
git init "$repo_dir"
git -C "$repo_dir" remote add origin https://github.com/redis/redis.git
git -C "$repo_dir" fetch --depth 1 origin ed65d734e73ac431686c2b14d58dfc21c0b954d6
git -C "$repo_dir" checkout --detach FETCH_HEAD
rm -rf "$repo_dir/.git"

make -C "$repo_dir" distclean
make -C "$repo_dir" -j2 MALLOC=libc CFLAGS='-fcommon'
make -C "$repo_dir" test

cd "$repo_dir"
port=16379
src/redis-server --bind 127.0.0.1 --protected-mode no --save '' \
    --appendonly no --port "$port" --daemonize yes
for _ in $(seq 1 100); do
    if [ "$(src/redis-cli -h 127.0.0.1 -p "$port" PING 2>/dev/null || true)" = PONG ]; then
        src/redis-cli -h 127.0.0.1 -p "$port" SHUTDOWN NOSAVE >/dev/null 2>&1 || true
        exit 0
    fi
    sleep 0.05
done
echo "Redis smoke test failed" >&2
exit 1
