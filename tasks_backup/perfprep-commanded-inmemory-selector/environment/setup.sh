#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
repo_dir=${REPO_DIR:-/app/commanded}
rm -rf "$repo_dir"
git clone https://github.com/commanded/commanded.git "$repo_dir"
cd "$repo_dir"
git checkout 4a6ecbf36b0ee19feaf5207696b3ee797cf2d272
rm -rf .git
mix local.hex --force
mix local.rebar --force
MIX_ENV=test mix deps.get
MIX_ENV=test mix compile
