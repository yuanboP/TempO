#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
export DEBIAN_FRONTEND=noninteractive
if [ "${SKIP_SYSTEM_DEPS:-0}" != "1" ]; then
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates git build-essential
  rm -rf /var/lib/apt/lists/*
fi

repo_dir="${REPO_DIR:-/app}"
staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT

git -C "$staging" init -q
git -C "$staging" remote add origin https://github.com/ash-project/ash_graphql.git
git -C "$staging" fetch -q --depth 1 origin 442b2572e7c3d9800712cd46c184751665dec535
git -C "$staging" checkout -q --detach FETCH_HEAD
rm -rf "$staging/.git"
mkdir -p "$repo_dir"
find "$repo_dir" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$staging/." "$repo_dir/"

cd "$repo_dir"
mix local.hex --force
mix local.rebar --force
mix deps.get
MIX_ENV=test mix compile
