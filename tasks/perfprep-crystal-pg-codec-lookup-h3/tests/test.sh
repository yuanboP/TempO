#!/usr/bin/env bash
set -uo pipefail
R="${VERIFIER_REWARD_PATH:-/logs/verifier/reward.txt}"; mkdir -p "$(dirname "$R")"
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/crystal
out="$(timeout 480 node --input-type=module < "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
