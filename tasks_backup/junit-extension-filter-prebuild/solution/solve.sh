#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/junit-framework
# Repo is a git repo (setup.sh re-inits it); fall back to patch if git apply is unavailable.
git apply "$HERE/reference_careful.patch" || patch -p1 < "$HERE/reference_careful.patch"
