#!/bin/bash
set -euo pipefail

repo_url="https://github.com/livebook-dev/livebook.git"
base_revision="864d500dcd1ff7d3af4f26cc32b8b8ab0bff9802"

mkdir -p /app
cd /app
git init -q
git remote add origin "$repo_url"
git fetch -q --depth 1 origin "$base_revision"
git checkout -q --detach FETCH_HEAD
rm -rf .git

mix local.hex --force
mix local.rebar --force
mix deps.get
mix compile

rm -rf /root/.cache/rebar3/hex/default/packages
