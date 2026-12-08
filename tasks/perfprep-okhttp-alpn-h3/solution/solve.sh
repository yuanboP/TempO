#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# reference_careful.sh decodes an embedded patch and applies it with `patch -p1`
# in the repo directory passed as its first argument (defaults to /workspace/okhttp).
bash "$HERE/reference_careful.sh" "${OKHTTP_REPO:-/workspace/okhttp}"
