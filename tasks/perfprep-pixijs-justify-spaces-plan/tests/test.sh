#!/usr/bin/env bash
# Evidence-mode wrapper. Always (re)writes /logs/verifier/reward.txt.
# reward 1.0 only on PASS(efficient); functional failure -> FAIL(correctness),
# correct-but-slow -> FAIL(regressed), both reward 0.0.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
export PIXIJS_REPO="${PIXIJS_REPO:-/workspace/pixijs}"
export PIXIJS_ORACLE_DEPS="${PIXIJS_ORACLE_DEPS:-/opt/pixi-oracle}"
cd "$PIXIJS_REPO"
out="$(timeout 480 node "$HERE/oracle.mjs" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
