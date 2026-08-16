#!/usr/bin/env bash
set -euo pipefail

unset PYTHONPATH

repo_dir="${REPO_DIR:-/app}"
before_sha="dc7bd4732d0c1c1db81e5b18bd1de6363d1f5d83"

rm -rf "$repo_dir"
git clone https://github.com/datafolklabs/cement.git "$repo_dir"
git -C "$repo_dir" checkout --detach "$before_sha"
rm -rf "$repo_dir/.git"

python -m pip install --disable-pip-version-check -e "$repo_dir[cli]"

test ! -e "$repo_dir/.git"
cement --version
