#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-install-recommends \
        build-essential ca-certificates git python3 tcl
    rm -rf /var/lib/apt/lists/*
else
    for command in cc git make python3; do
        command -v "$command" >/dev/null
    done
fi

target_dir="${TARGET_DIR:-/app/redis}"
before_sha="ed65d734e73ac431686c2b14d58dfc21c0b954d6"

rm -rf "$target_dir"
mkdir -p "$(dirname "$target_dir")"
git init -q "$target_dir"
git -C "$target_dir" remote add origin https://github.com/redis/redis.git
git -C "$target_dir" fetch -q --depth 1 origin "$before_sha"
git -C "$target_dir" checkout -q --detach FETCH_HEAD
test "$(git -C "$target_dir" rev-parse HEAD)" = "$before_sha"
rm -rf "$target_dir/.git"

make -C "$target_dir" distclean
make -C "$target_dir" -j2 MALLOC=libc CFLAGS='-fcommon -O2'

test -x "$target_dir/src/redis-server"
test -x "$target_dir/src/redis-cli"

smoke_dir="$(mktemp -d)"
smoke_port="$(python3 - <<'PYPORT'
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    print(sock.getsockname()[1])
PYPORT
)"
"$target_dir/src/redis-server" \
    --bind 127.0.0.1 --protected-mode no --save '' --appendonly no \
    --port "$smoke_port" --dir "$smoke_dir" >"$smoke_dir/server.log" 2>&1 &
server_pid=$!
cleanup() {
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    rm -rf "$smoke_dir"
}
trap cleanup EXIT
for _ in $(seq 1 100); do
    if [ "$("$target_dir/src/redis-cli" -h 127.0.0.1 -p "$smoke_port" PING 2>/dev/null || true)" = "PONG" ]; then
        exit 0
    fi
    sleep 0.05
done
cat "$smoke_dir/server.log" >&2
exit 1
