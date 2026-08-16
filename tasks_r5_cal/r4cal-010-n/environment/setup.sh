#!/usr/bin/env bash
set -euo pipefail

rm -rf /app
git clone --filter=blob:none https://github.com/nats-io/nats-server.git /app
cd /app
git checkout --detach 037094da7e9648ec4829f8fd2a4d0e5ed834eb7f
go mod download
go test ./server -run '^$' -count=1
rm -rf .git
