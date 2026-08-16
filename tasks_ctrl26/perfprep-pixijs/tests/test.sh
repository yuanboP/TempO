#!/usr/bin/env bash
# Evidence-mode wrapper. Never aborts before recording a reward; always exit 0.
# The oracle rebuilds lib/ itself (npm run build:lib) and prints a METRIC line
# plus exactly one of PASS(efficient) / FAIL(regressed) / FAIL(correctness).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/pixijs
out="$(PIXI_REPO=/workspace/pixijs timeout 540 node "$HERE/oracle.mjs" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; else echo "0.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
