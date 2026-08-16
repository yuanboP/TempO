#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
repo=/workspace/fiber
commit=61997d2ddad862805eadf062cc540cec12f3e07d

rm -rf "$repo"
git clone https://github.com/gofiber/fiber.git "$repo"
git -C "$repo" checkout --detach "$commit"
rm -rf "$repo/.git"

tool_root=/workspace/.tools/go
if [ ! -x "$tool_root/bin/go" ] || ! "$tool_root/bin/go" version | grep -q 'go1\.25\.'; then
  tmp=$(mktemp -d)
  curl -fsSLo "$tmp/go.tgz" https://go.dev/dl/go1.25.0.linux-amd64.tar.gz
  rm -rf "$tool_root"
  mkdir -p "$tool_root"
  tar -xzf "$tmp/go.tgz" -C "$tool_root" --strip-components=1
  rm -rf "$tmp"
fi
export PATH="$tool_root/bin:$PATH"

cd "$repo"
GOTOOLCHAIN=local go mod download
GOTOOLCHAIN=local go test . -run '^$' -count=0
