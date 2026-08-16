#!/bin/bash
set -Eeuo pipefail

repo_url="https://github.com/open-telemetry/opentelemetry-collector-contrib.git"
repo_commit="077c80145b293a4a9a343a764acf66abbc15b997"
repo_dir="/workspace/repo"

rm -rf "$repo_dir"
git clone --filter=blob:none --no-checkout "$repo_url" "$repo_dir"
git -C "$repo_dir" fetch --depth=1 origin "$repo_commit"
git -C "$repo_dir" checkout --detach FETCH_HEAD

cd "$repo_dir/processor/lookupprocessor"
go mod download
go test ./...

rm -rf "$repo_dir/.git"
