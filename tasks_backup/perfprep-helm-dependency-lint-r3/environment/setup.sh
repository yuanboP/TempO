#!/usr/bin/env bash
set -euo pipefail

repo_dir="${1:-/app}"
before_sha="bd09f1fbecea88e16299b60f42f266d9f6923813"

rm -rf "$repo_dir"
git init -q "$repo_dir"
git -C "$repo_dir" remote add origin https://github.com/helm/helm.git
git -C "$repo_dir" fetch -q --depth=1 origin "$before_sha"
git -C "$repo_dir" checkout -q --detach FETCH_HEAD
test "$(git -C "$repo_dir" rev-parse HEAD)" = "$before_sha"
rm -rf "$repo_dir/.git"

cd "$repo_dir"
GO111MODULE=on go mod download
make build GIT_COMMIT="$before_sha" GIT_SHA="${before_sha:0:8}" GIT_DIRTY=clean
test -x bin/helm
