#!/usr/bin/env bash
set -euo pipefail

work=/tmp/triton-client-setup
rm -rf "$work" /workspace/client
mkdir -p "$work"

git clone --filter=blob:none --no-checkout https://github.com/triton-inference-server/client.git "$work/base"
git -C "$work/base" checkout --detach 39dcd33d33237074e6bfcf0436008b0c15a93bc6

git clone --filter=blob:none --no-checkout https://github.com/triton-inference-server/client.git "$work/prefetch"
git -C "$work/prefetch" fetch origin refs/pull/882/head:refs/remotes/origin/dependency-manifest
git -C "$work/prefetch" checkout --detach refs/remotes/origin/dependency-manifest
cargo fetch --locked --manifest-path "$work/prefetch/src/rust/triton-client/Cargo.toml"

rm -rf "$work/base/.git" "$work/prefetch"
mkdir -p /workspace
mv "$work/base" /workspace/client
rm -rf "$work"
