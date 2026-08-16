#!/usr/bin/env bash
set -euo pipefail

repo_url=https://github.com/kubernetes-sigs/external-dns.git
repo_commit=8aa2eeadbc9a995f8b0322401cbdf3248fcd95fd
repo_dir=/workspace/external-dns

rm -rf "$repo_dir"
mkdir -p /workspace
git clone --filter=blob:none --no-checkout "$repo_url" "$repo_dir"
git -C "$repo_dir" checkout --detach "$repo_commit"
rm -rf "$repo_dir/.git"

cd "$repo_dir"
go mod download
go test ./provider/aws -run '^$'
