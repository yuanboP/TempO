#!/usr/bin/env bash
# Evidence-mode wrapper: always (re)writes /logs/verifier/reward.txt.
# reward 0.0 by default; 1.0 only when the oracle emits PASS(efficient).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/gun
export PLAYWRIGHT_MODULE=/workspace/.benchmark/node_modules/playwright
export LD_LIBRARY_PATH=/workspace/.benchmark/libs/root/usr/lib/x86_64-linux-gnu:/workspace/.benchmark/libs/root/lib/x86_64-linux-gnu
export PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1
out="$(timeout 480 node "$HERE/oracle.js" /workspace/gun 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
