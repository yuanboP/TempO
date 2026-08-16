#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
repo_dir="${REPO_DIR:-/app/fastify}"
parent_commit="3983cce8124714242099e8756a7a9a80a0ba0aea"

rm -rf "$repo_dir"
git clone --filter=blob:none https://github.com/fastify/fastify.git "$repo_dir"
git -C "$repo_dir" checkout --detach "$parent_commit"
rm -rf "$repo_dir/.git"
npm --prefix "$repo_dir" install --ignore-scripts --no-audit --no-fund
