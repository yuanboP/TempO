#!/usr/bin/env bash
set -uo pipefail
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
R="$LOG_DIR/reward.txt"; mkdir -p "$LOG_DIR"
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/icu4x
out="$(timeout 480 bash "$HERE/oracle.sh" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
