#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/cowboy}"

if command -v apt-get >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-install-recommends \
        git make erlang-base erlang-dev erlang-tools erlang-eunit \
        erlang-common-test erlang-crypto erlang-inets erlang-ssl \
        erlang-public-key erlang-asn1 ca-certificates
fi

rm -rf "$REPO_DIR"
git clone https://github.com/ninenines/cowboy.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach 55e98f4f61b8a7da470bed5e1473c1a186cf8c1f
mkdir -p "$REPO_DIR/deps"
git clone https://github.com/ninenines/ranch.git "$REPO_DIR/deps/ranch"
git -C "$REPO_DIR/deps/ranch" checkout --detach 0.6.1

rm -rf "$REPO_DIR/.git" "$REPO_DIR/deps/ranch/.git"

# Modern OTP releases diagnose APIs that were valid for this 2013 tree.
# Keep the warnings visible but do not promote them to build failures.
sed -i 's/-Werror //' "$REPO_DIR/Makefile" "$REPO_DIR/deps/ranch/Makefile"

make -C "$REPO_DIR/deps/ranch"
make -C "$REPO_DIR" app
