#!/bin/bash
set -euo pipefail
export GH_TOKEN=
export DEBIAN_FRONTEND=noninteractive
if [ "$(id -u)" -eq 0 ]; then
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates git g++ cmake make python3 patch
  rm -rf /var/lib/apt/lists/*
else
  for command in git g++ python3 patch; do
    command -v "$command" >/dev/null || { echo "missing dependency: $command" >&2; exit 1; }
  done
fi
workdir="${1:-/app}"
mkdir -p "$workdir"
find "$workdir" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
git clone --no-tags https://github.com/yhirose/cpp-httplib.git "$workdir"
git -C "$workdir" checkout --detach 27b73f050ee5d55b7552a3f18a5f345755673de8
rm -rf "$workdir/.git"
