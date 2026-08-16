#!/usr/bin/env bash
set -euo pipefail

tools_dir="${HARBOR_TOOLS_DIR:-/workspace/.tools}"
if ! command -v go >/dev/null 2>&1; then
    case "$(uname -m)" in
        x86_64) go_arch="amd64" ;;
        aarch64|arm64) go_arch="arm64" ;;
        *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
    esac
    go_version="1.22.5"
    archive="$(mktemp)"
    mkdir -p "$tools_dir"
    curl -fsSL "https://go.dev/dl/go${go_version}.linux-${go_arch}.tar.gz" -o "$archive"
    rm -rf "$tools_dir/go"
    tar -C "$tools_dir" -xzf "$archive"
    rm -f "$archive"
fi
export PATH="$tools_dir/go/bin:$PATH"

repo_dir="${1:-/workspace/conc}"
rm -rf "$repo_dir"
git clone https://github.com/sourcegraph/conc.git "$repo_dir"
git -C "$repo_dir" checkout 4afefce20f9b00e927315b4c3cdc792fb824780c
rm -rf "$repo_dir/.git"
cd "$repo_dir"
go mod download
go test ./...
