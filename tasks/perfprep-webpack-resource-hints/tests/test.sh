#!/usr/bin/env bash
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"            # default FAIL; overwritten to 1.0 only on proven-efficient
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/webpack        # repo the oracle requires (WEBPACK_REPO/cwd)
out="$(timeout 300 node "$HERE/oracle.js" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
