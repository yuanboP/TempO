#!/usr/bin/env bash
set -uo pipefail
R="${REWARD_FILE:-/logs/verifier/reward.txt}"; mkdir -p "$(dirname "$R")"
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
target_dir="${TARGET_DIR:-/app/redis}"
cd "$target_dir"
out="$(timeout 480 python3 "$HERE/oracle.py" --repo "$target_dir" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
