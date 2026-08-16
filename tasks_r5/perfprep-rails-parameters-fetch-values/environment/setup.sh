#!/usr/bin/env bash
set -euo pipefail

repo_dir=/app/rails
repo_url=https://github.com/rails/rails.git
parent_revision=9455f446b1731c36b18522f2a46a7a2ac84830fc

mkdir -p "$repo_dir"
git init -q "$repo_dir"
git -C "$repo_dir" remote add origin "$repo_url"
git -C "$repo_dir" fetch -q --depth=1 origin "$parent_revision"
git -C "$repo_dir" checkout -q --detach FETCH_HEAD
rm -rf "$repo_dir/.git"

cat > "$repo_dir/Gemfile.benchmark" <<'GEMFILE'
source "https://rubygems.org"

gem "activesupport", path: "activesupport"
gem "actionview", path: "actionview"
gem "actionpack", path: "actionpack"
GEMFILE

cd "$repo_dir"
BUNDLE_GEMFILE="$repo_dir/Gemfile.benchmark" bundle install --jobs 2 --retry 3

test ! -e "$repo_dir/.git"
