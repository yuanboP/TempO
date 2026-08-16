#!/usr/bin/env bash
set -uo pipefail

REWARD_FILE=${REWARD_FILE:-/logs/verifier/reward.txt}
TEST_ROOT=${TEST_ROOT:-/tests}
OUTPUT_FILE=/tmp/elysia-oracle-output.txt
BUN=${BUN:-/workspace/.local/bin/bun}
mkdir -p "$(dirname "$REWARD_FILE")"
echo 0.0 > "$REWARD_FILE"

set +e
timeout 240s "$BUN" "$TEST_ROOT/oracle.ts" > "$OUTPUT_FILE" 2>&1
status=$?
set -e

verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT_FILE" || true)
last_verdict=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT_FILE" | tail -n 1 || true)

if [ "$status" -ne 0 ] || [ "$verdict_count" -ne 1 ]; then
	grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$OUTPUT_FILE" || true
	echo "note=oracle exited with status $status and emitted $verdict_count canonical verdicts"
	echo 'FAIL(correctness)'
	exit 0
fi

cat "$OUTPUT_FILE"
if printf '%s\n' "$last_verdict" | grep -xq '^PASS(efficient)$'; then
	echo 1.0 > "$REWARD_FILE"
fi

exit 0
