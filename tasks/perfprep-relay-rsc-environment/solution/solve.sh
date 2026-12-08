#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/relay
patch -p1 < "$HERE/reference_careful.patch"
