#!/usr/bin/env bash
set -euo pipefail

: "${GH_TOKEN:?GH_TOKEN must be set for gh api}"

before_sha="d709e0bc277255c2a857f138cc694028273d8697"
repo_dir="${1:-/workspace/mantine}"
tools_dir="${repo_dir}.tools"
archive="$(mktemp)"

rm -rf "$repo_dir" "$tools_dir"
mkdir -p "$repo_dir" "$tools_dir/node"

gh api -H 'Accept: application/vnd.github+json' \
  "repos/mantinedev/mantine/tarball/${before_sha}" > "$archive"
tar -xzf "$archive" -C "$repo_dir" --strip-components=1
rm -f "$archive"
rm -rf "$repo_dir/.git"

case "$(uname -m)" in
  x86_64) node_arch="x64" ;;
  aarch64) node_arch="arm64" ;;
  *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

curl -fsSL "https://nodejs.org/dist/v26.3.0/node-v26.3.0-linux-${node_arch}.tar.xz" \
  -o "$tools_dir/node.tar.xz"
tar -xJf "$tools_dir/node.tar.xz" -C "$tools_dir/node" --strip-components=1
rm -f "$tools_dir/node.tar.xz"

export PATH="$tools_dir/node/bin:$PATH"
cd "$repo_dir"
corepack enable
corepack prepare yarn@4.17.0 --activate
yarn install --immutable
mkdir -p apps/mantine.dev/src/.docgen
yarn docs:sponsors
yarn build
yarn docs:docgen
yarn build core
