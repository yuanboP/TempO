#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=

target="${TASK_WORKDIR:-/app}"
mkdir -p "$target"
find "$target" -mindepth 1 -maxdepth 1 -exec rm -rf {} +

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

case "$(uname -m)" in
  x86_64) go_arch="amd64" ;;
  aarch64|arm64) go_arch="arm64" ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
mkdir -p "$target/.tools" "$tmp/repo"
curl -fsSL "https://go.dev/dl/go1.22.12.linux-${go_arch}.tar.gz" -o "$tmp/go1.22.tgz"
tar -C "$target/.tools" -xzf "$tmp/go1.22.tgz"
curl -fsSL "https://go.dev/dl/go1.14.15.linux-${go_arch}.tar.gz" -o "$tmp/go-old.tgz"
mkdir -p "$target/.tools/go-old"
tar -C "$target/.tools/go-old" --strip-components=1 -xzf "$tmp/go-old.tgz"
export PATH="$target/.tools/go/bin:$PATH"
export GOTOOLCHAIN=local

git -C "$tmp/repo" init -q
git -C "$tmp/repo" remote add origin https://github.com/go-chi/chi.git
git -C "$tmp/repo" fetch -q --depth=1 origin 60b4f5f52d70851dc4802f68ef96794302bdf854
git -C "$tmp/repo" checkout -q --detach FETCH_HEAD
rm -rf "$tmp/repo/.git"
cp -a "$tmp/repo/." "$target/"

cd "$target"
go mod download
go test ./...
