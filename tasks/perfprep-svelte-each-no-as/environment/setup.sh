#!/usr/bin/env bash
set -euo pipefail

readonly BEFORE_SHA="a39605ec7a4437cc30e48e2f8f5f55b28a6a79c1"
readonly REPOSITORY_URL="https://github.com/sveltejs/svelte.git"
readonly REPO_DIR="${REPO_DIR:-/app}"
readonly CHECKOUT_DIR="$(mktemp -d)"

cleanup() {
	rm -rf "$CHECKOUT_DIR"
}
trap cleanup EXIT

if ! command -v git >/dev/null 2>&1; then
	apt-get update
	apt-get install -y --no-install-recommends git ca-certificates
	rm -rf /var/lib/apt/lists/*
fi

git -C "$CHECKOUT_DIR" init -q
git -C "$CHECKOUT_DIR" remote add origin "$REPOSITORY_URL"
git -C "$CHECKOUT_DIR" fetch --depth=1 origin "$BEFORE_SHA"
git -C "$CHECKOUT_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$CHECKOUT_DIR/.git"

mkdir -p "$REPO_DIR"
find "$REPO_DIR" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$CHECKOUT_DIR/." "$REPO_DIR/"

corepack prepare pnpm@9.4.0 --activate
corepack enable
cd "$REPO_DIR"
pnpm install --frozen-lockfile
pnpm --filter svelte build
