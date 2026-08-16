#!/bin/bash
set -euo pipefail

export GH_TOKEN=
export PYTHONNOUSERSITE=1
export PYTHONPATH=
REPO_DIR="${REPO_DIR:-/app}"
PARENT_COMMIT="57bdb520a2e3263bba33ccd15d979470ad978b2e"
TMP_REPO="$(mktemp -d)"
trap 'rm -rf "$TMP_REPO"' EXIT

if ! command -v git >/dev/null 2>&1; then
    apt-get update
    apt-get install -y --no-install-recommends git ca-certificates
    rm -rf /var/lib/apt/lists/*
fi

git clone --quiet https://github.com/bottlepy/bottle.git "$TMP_REPO/bottle"
git -C "$TMP_REPO/bottle" checkout --quiet "$PARENT_COMMIT"
rm -rf "$TMP_REPO/bottle/.git"
mkdir -p "$REPO_DIR"
find "$REPO_DIR" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
cp -a "$TMP_REPO/bottle/." "$REPO_DIR/"
python -m pip install --disable-pip-version-check --no-cache-dir --user -e "$REPO_DIR"
