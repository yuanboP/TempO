#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=

repo_dir="${REPO_DIR:-/workspace/echo}"
parent_commit="030f1b31bd6ddb1cc0d5a74b9f4f6fb89e748dc1"
rm -rf "$repo_dir"
mkdir -p "$(dirname "$repo_dir")"
git clone --filter=blob:none https://github.com/labstack/echo.git "$repo_dir"
git -C "$repo_dir" checkout --detach "$parent_commit"
rm -rf "$repo_dir/.git"

if ! command -v go >/dev/null 2>&1; then
  arch="$(uname -m)"
  case "$arch" in
    x86_64) goarch="amd64" ;;
    aarch64) goarch="arm64" ;;
    *) echo "unsupported architecture: $arch" >&2; exit 1 ;;
  esac
  curl -fsSLo /tmp/go.tar.gz "https://go.dev/dl/go1.25.0.linux-${goarch}.tar.gz"
  rm -rf /usr/local/go
  tar -C /usr/local -xzf /tmp/go.tar.gz
  ln -sf /usr/local/go/bin/go /usr/local/bin/go
fi

cd "$repo_dir"
go mod download
go test -run '^$' ./... >/dev/null
