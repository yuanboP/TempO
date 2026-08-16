#!/bin/bash
set -euo pipefail

readonly PARENT_COMMIT="270acebe3d76779dcb0e97c40b0271b2103cbfc9"
readonly WORKDIR="${HARBOR_WORKDIR:-/repo}"
readonly CLONE_DIR="$(mktemp -d)"
trap 'rm -rf "$CLONE_DIR"' EXIT

if [[ "$WORKDIR" == "/" ]]; then
  echo "refusing to prepare the task in /" >&2
  exit 1
fi

mkdir -p "$WORKDIR"
git clone --filter=blob:none --no-checkout https://github.com/elixir-ecto/ecto.git "$CLONE_DIR/repo"
git -C "$CLONE_DIR/repo" checkout --detach "$PARENT_COMMIT"
test "$(git -C "$CLONE_DIR/repo" rev-parse HEAD)" = "$PARENT_COMMIT"
rm -rf "$CLONE_DIR/repo/.git"

find "$WORKDIR" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$CLONE_DIR/repo/." "$WORKDIR/"
cd "$WORKDIR"

mix local.hex --force
mix local.rebar --force
mix deps.get --only test
MIX_ENV=test mix compile
