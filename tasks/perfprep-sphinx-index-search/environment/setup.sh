#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl git patch python3.10 python3.10-venv xz-utils
rm -rf /var/lib/apt/lists/*

case "$(uname -m)" in
  x86_64) node_arch=x64 ;;
  aarch64) node_arch=arm64 ;;
  *) printf 'Unsupported architecture: %s\n' "$(uname -m)" >&2; exit 1 ;;
esac
curl -fsSL "https://nodejs.org/dist/v16.20.2/node-v16.20.2-linux-${node_arch}.tar.xz" \
  | tar -xJ -C /usr/local --strip-components=1

workspace=${WORKSPACE:-/workspace}
repo="$workspace/sphinx"
rm -rf "$repo"
git clone https://github.com/sphinx-doc/sphinx.git "$repo"
git -C "$repo" checkout --detach 56fd7fb8ae1e11937285f6607c43552b9e729ba6
rm -rf "$repo/.git"

python3.10 -m venv "$repo/.venv"
"$repo/.venv/bin/python" -m pip install --upgrade pip
(
  cd "$repo"
  .venv/bin/python -m pip install -e '.[test]'
  npm ci
)

printf 'Repository ready at %s with %s and %s\n' \
  "$repo" "$("$repo/.venv/bin/python" --version)" "$(node --version)"
