#!/usr/bin/env bash
set -euo pipefail

repo_dir=/workspace
rm -rf "$repo_dir"
git init "$repo_dir"
git -C "$repo_dir" remote add origin https://github.com/kubernetes/kube-state-metrics.git
git -C "$repo_dir" fetch --depth 1 origin b8aa7d432eb73158f23d5265ecf211b7108a3374
git -C "$repo_dir" checkout --detach FETCH_HEAD

git -C "$repo_dir" remote remove origin
go env -w GOTOOLCHAIN=local
go -C "$repo_dir" mod download
GOMAXPROCS=2 go -C "$repo_dir" test ./pkg/app -run '^$' -count=0
rm -rf "$repo_dir/.git"
