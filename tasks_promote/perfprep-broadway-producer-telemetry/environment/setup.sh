#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=

repo_dir=/workspace/broadway
rm -rf "$repo_dir"
git clone https://github.com/elixir-broadway/broadway.git "$repo_dir"
cd "$repo_dir"
git checkout --detach 966c59ad95ddb6aa75c91e71848cfc617bef3a8e
rm -rf .git

mix local.hex --force
mix local.rebar --force
MIX_ENV=test mix deps.get
MIX_ENV=test mix compile
