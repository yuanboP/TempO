#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=

if ! command -v go >/dev/null 2>&1; then
  curl -fsSL https://go.dev/dl/go1.22.12.linux-amd64.tar.gz -o /tmp/go.tgz
  rm -rf /usr/local/go
  tar -C /usr/local -xzf /tmp/go.tgz
  ln -sf /usr/local/go/bin/go /usr/local/bin/go
  ln -sf /usr/local/go/bin/gofmt /usr/local/bin/gofmt
  rm -f /tmp/go.tgz
fi

repo=/root/prometheus
commit=6150e1ca0ede508e56414363cc9062ef522db518

rm -rf "$repo"
mkdir -p "$repo"
git -C "$repo" init
git -C "$repo" remote add origin https://github.com/prometheus/prometheus.git
git -C "$repo" fetch --depth=1 origin "$commit"
git -C "$repo" checkout --detach FETCH_HEAD
rm -rf "$repo/.git"

cd "$repo"
GOTOOLCHAIN=local go mod download
GOTOOLCHAIN=local go test ./web/api/v1 -run '^TestParseDuration$' -count=1 -timeout=10m
