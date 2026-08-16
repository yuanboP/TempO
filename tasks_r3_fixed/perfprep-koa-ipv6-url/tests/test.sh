#!/usr/bin/env bash
# Harbor 2.0 wrapper: runs the repaired oracle against the agent's tree.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
NODE8="/workspace/.tools/node-v8.17.0-linux-x64/bin"
if [ -d "$NODE8" ]; then export PATH="$NODE8:$PATH"; fi
out="$(timeout 540 node "$HERE/oracle.js" /workspace/koa 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
