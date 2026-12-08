#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app/effector}"
BEFORE_SHA="e16012e2d6ec1479b96923ac4d4dba74d2a74694"

apt-get update
apt-get install -y --no-install-recommends git ca-certificates
rm -rf /var/lib/apt/lists/*

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/effector/effector.git
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

# The node base image already ships a yarn shim at /usr/local/bin/yarn, so pin the
# desired classic yarn with --force to overwrite it (plain install fails EEXIST).
npm install --global --force yarn@1.22.19
cd "$REPO_DIR"
yarn install --frozen-lockfile
yarn build
