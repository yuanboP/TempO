#!/usr/bin/env bash
set -euo pipefail

REPO_DIR=/workspace/svelte
BEFORE_SHA=0da09fe80163c89ba2756c7500ac2eee713e612d

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
cd "$REPO_DIR"
git init -q
git remote add origin https://github.com/sveltejs/svelte.git
# Fetch the pinned commit directly. A plain clone no longer reaches it because the
# svelte repository was reorganized into a monorepo and the branch that once carried
# this commit is gone, but GitHub still serves the object by SHA.
git fetch --depth 1 origin "$BEFORE_SHA"
git checkout --detach FETCH_HEAD
rm -rf .git

# node:14-bullseye already ships a yarn shim; --force overwrites its symlinks so the
# pinned yarn version can be installed without an EEXIST failure.
npm install --global --force yarn@1.22.22
yarn import
# --ignore-scripts: svelte's `prepare` lifecycle runs `rollup` (a devDependency)
# during install, which races with dependency linking on this toolchain and aborts the
# install. Skip lifecycle scripts here and run the build explicitly once deps exist.
PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=1 yarn install --frozen-lockfile --ignore-scripts
yarn build
