#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/gun
# reference_careful.sh runs reference_naive.sh (both live beside this script)
# and then patches sea.js with the careful remembered-auth provider.
sh "$HERE/reference_careful.sh"
