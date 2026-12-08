#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/spark
patch -p0 < "$HERE/reference_careful.patch"
