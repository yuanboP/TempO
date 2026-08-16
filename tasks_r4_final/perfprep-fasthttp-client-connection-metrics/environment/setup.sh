#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=

repo=/workspace/fasthttp
parent=c1e4fdd5b53f41d7ada1018d023f14f51bdcf60a

rm -rf "$repo"
git clone https://github.com/valyala/fasthttp.git "$repo"
git -C "$repo" checkout --detach "$parent"
rm -rf "$repo/.git"

case "$(uname -m)" in
  x86_64) goarch=amd64 ;;
  aarch64|arm64) goarch=arm64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

go_bin=$(command -v go || true)
if [[ -z "$go_bin" || "$($go_bin env GOVERSION 2>/dev/null || true)" != go1.25.* ]]; then
  tool_root=/workspace/.tools/go
  mkdir -p /workspace/.tools
  curl -fsSL "https://go.dev/dl/go1.25.1.linux-${goarch}.tar.gz" -o /tmp/go1.25.1.tar.gz
  rm -rf "$tool_root"
  mkdir -p "$tool_root"
  tar -C "$tool_root" --strip-components=1 -xzf /tmp/go1.25.1.tar.gz
  go_bin="$tool_root/bin/go"
fi

cd "$repo"
"$go_bin" mod download
"$go_bin" test . ./fasthttputil
