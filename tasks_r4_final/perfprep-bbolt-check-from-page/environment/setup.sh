#!/bin/bash
set -euo pipefail
export GH_TOKEN=

repo_dir="${REPO_DIR:-/app}"
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

git clone https://github.com/etcd-io/bbolt.git "$tmp_dir/bbolt"
git -C "$tmp_dir/bbolt" checkout a718144dd11f9e0fb770592d5a5f217b639711c4
rm -rf "$tmp_dir/bbolt/.git"

mkdir -p "$repo_dir"
find "$repo_dir" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$tmp_dir/bbolt/." "$repo_dir/"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends valgrind
rm -rf /var/lib/apt/lists/*

cd "$repo_dir"
go mod download
CGO_ENABLED=0 go build ./cmd/bbolt
