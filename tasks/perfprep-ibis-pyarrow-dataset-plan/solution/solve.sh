#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR=/root/ibis bash "$HERE/reference_careful.sh"
