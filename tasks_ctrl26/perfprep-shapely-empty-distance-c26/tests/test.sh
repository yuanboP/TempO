#!/usr/bin/env bash
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /app/shapely
export GEOS_CONFIG=/opt/geos/bin/geos-config
export LD_LIBRARY_PATH="/opt/geos/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
PY=python3
out="$(timeout 480 "$PY" "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
