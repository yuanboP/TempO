#!/usr/bin/env bash
set -euo pipefail

destination="${1:-/app}"
repository_url="https://github.com/graphql-hive/graphql-modules.git"
before_sha="5f1998b24b04477c59d27a86a39b85a05ffda2ff"

rm -rf "$destination"
git clone --no-tags "$repository_url" "$destination"
cd "$destination"
git checkout --detach "$before_sha"
rm -rf .git
corepack yarn install --frozen-lockfile
corepack yarn build
