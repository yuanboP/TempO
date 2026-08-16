#!/bin/bash
set -uo pipefail

REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
TESTS_DIR="${TESTS_DIR:-/tests}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"

output="$(timeout 75s python "$TESTS_DIR/oracle.py" 2>&1)"
status=$?
diagnostics="$(printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
[ -z "$diagnostics" ] || printf '%s\n' "$diagnostics"

verdicts="$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
verdict_count="$(printf '%s\n' "$verdicts" | grep -c . || true)"
if [ "$status" -eq 0 ] && [ "$verdict_count" -eq 1 ]; then
    verdict="$verdicts"
else
    printf 'note=oracle process failed or emitted an invalid verdict count\n'
    verdict='FAIL(correctness)'
fi
printf '%s\n' "$verdict"

if printf '%s\n' "$verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
    printf '1.0\n' > "$REWARD_FILE"
fi
