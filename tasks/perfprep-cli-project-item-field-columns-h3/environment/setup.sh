#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
repo_dir="${REPO_DIR:-/workspace/cli}"
go_version="1.26.5"
go_root="/opt/go-${go_version}"

rm -rf "$repo_dir"
git clone https://github.com/cli/cli.git "$repo_dir"
git -C "$repo_dir" checkout --detach ae66a1c02e08366858f3070664f493afbe0cdf18
test "$(git -C "$repo_dir" rev-parse HEAD)" = "ae66a1c02e08366858f3070664f493afbe0cdf18"
rm -rf "$repo_dir/.git"

if ! command -v go >/dev/null 2>&1 || [ "$(go version 2>/dev/null | awk '{print $3}')" != "go${go_version}" ]; then
  archive="/tmp/go${go_version}.linux-amd64.tar.gz"
  curl -fsSLo "$archive" "https://go.dev/dl/go${go_version}.linux-amd64.tar.gz"
  rm -rf "$go_root"
  mkdir -p "$go_root"
  tar -C "$go_root" --strip-components=1 -xzf "$archive"
  ln -sfn "$go_root/bin/go" /usr/local/bin/go
  ln -sfn "$go_root/bin/gofmt" /usr/local/bin/gofmt
  rm -f "$archive"
fi

cd "$repo_dir"
export GOTOOLCHAIN=local
go mod download
go test ./pkg/cmd/project/item-list ./pkg/cmd/project/shared/queries
