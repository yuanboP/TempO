#!/usr/bin/env bash
set -euo pipefail

repo_dir=/workspace/ast-grep
base_revision=84eb69d92f157ca2ba71ebf74d934f6b71c3d83f

rm -rf "$repo_dir"
mkdir -p /workspace
git init -q "$repo_dir"
git -C "$repo_dir" remote add origin https://github.com/ast-grep/ast-grep.git
git -C "$repo_dir" fetch -q --depth 1 origin "$base_revision"
git -C "$repo_dir" checkout -q --detach FETCH_HEAD
rm -rf "$repo_dir/.git"

rustup component add llvm-tools-preview
cd "$repo_dir"
RUSTFLAGS='-C instrument-coverage' cargo build --release -p ast-grep
rm -rf /usr/local/cargo/git
