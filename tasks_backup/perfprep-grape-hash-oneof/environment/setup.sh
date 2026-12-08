#!/usr/bin/env bash
set -euo pipefail

repo_dir="${REPO_DIR:-/workspace/grape}"
tools_dir="${TOOLS_DIR:-/workspace/.tools}"
ruby_dir="$tools_dir/portable-ruby"

rm -rf "$repo_dir"
git clone https://github.com/ruby-grape/grape.git "$repo_dir"
git -C "$repo_dir" checkout --detach 4e2fc0f7f7452c746bfd35ab98de4c129b5f9b60
rm -rf "$repo_dir/.git"

mkdir -p "$tools_dir"
if [[ ! -x "$ruby_dir/bin/ruby" ]]; then
  archive="$tools_dir/portable-ruby.tar.gz"
  curl -fsSL -o "$archive" \
    https://github.com/Homebrew/homebrew-portable-ruby/releases/download/3.4.5/portable-ruby-3.4.5.x86_64_linux.bottle.tar.gz
  rm -rf "$ruby_dir"
  mkdir -p "$ruby_dir"
  tar -xzf "$archive" -C "$ruby_dir" --strip-components=2
  rm -f "$archive"
fi

export PATH="$ruby_dir/bin:$PATH"
cd "$repo_dir"
bundle config set --local path vendor/bundle
bundle config set --local without 'development test'
bundle install --jobs 2 --retry 3
