#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
repo_url="https://github.com/ash-project/ash_postgres.git"
parent_commit="b6ce9432ae0f649678fda5afeda49318725d199d"
rm -rf /workspace/ash_postgres
git clone --quiet "$repo_url" /workspace/ash_postgres
cd /workspace/ash_postgres
git checkout --quiet --detach "$parent_commit"
rm -rf .git
mix local.hex --force
mix local.rebar --force
mix deps.get
mix compile
