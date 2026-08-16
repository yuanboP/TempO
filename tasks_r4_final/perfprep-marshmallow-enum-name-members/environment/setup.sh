#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
repo_dir="${REPO_DIR:-/app}"
parent_commit="252090c7c707166cf4fcfcdc73eb4376b7bbc4b7"
staging_dir="$(mktemp -d)"
trap 'rm -rf "$staging_dir"' EXIT

git clone https://github.com/marshmallow-code/marshmallow.git "$staging_dir/repo"
rm -rf "$repo_dir"
cp -a "$staging_dir/repo" "$repo_dir"
git -C "$repo_dir" switch --detach "$parent_commit"
test "$(git -C "$repo_dir" rev-parse HEAD)" = "$parent_commit"
rm -rf "$repo_dir/.git"
python -m venv "$repo_dir/.venv"
mkdir -p "$repo_dir/.home"
HOME="$repo_dir/.home" PYTHONPATH= PYTHONNOUSERSITE=1 PIP_CONFIG_FILE=/dev/null "$repo_dir/.venv/bin/python" -m pip install --no-cache-dir -e "$repo_dir" pytest simplejson
