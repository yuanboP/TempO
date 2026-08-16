#!/usr/bin/env bash
set -euo pipefail

export MIX_ENV=test
export HEX_HTTP_CONCURRENCY=2
export HEX_HTTP_TIMEOUT=120

repo_host="github.com"
repo_path="phoenixframework/phoenix.git"
base_commit="bb81d88844302c65a97473459d6ecfca3e685af8"

rm -rf /app
git clone --filter=blob:none --no-checkout "https://${repo_host}/${repo_path}" /app
git -C /app checkout --detach "${base_commit}"

cd /app
mix local.hex --force
mix local.rebar --force
mix deps.get
mix compile

rm -rf /app/.git /root/.cache /tmp/setup.sh
