#!/usr/bin/env bash
set -uo pipefail
ROOT="${DBAL_ROOT:-/workspace/dbal}"
TASK_ROOT="${TASK_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"
set +e
OUTPUT=$(cd "$ROOT" && timeout 180 php "$TASK_ROOT/tests/oracle.php" 2>&1)
STATUS=$?
set -e
CANONICAL=$(printf '%s\n' "$OUTPUT" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
COUNT=$(printf '%s\n' "$CANONICAL" | sed '/^$/d' | wc -l)
if [[ $STATUS -ne 0 || $COUNT -ne 1 ]]; then
  printf '%s\n' "$OUTPUT" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true
  printf 'note=oracle exited with status %s or emitted %s canonical verdict lines\n' "$STATUS" "$COUNT"
  FINAL_VERDICT='FAIL(correctness)'
  printf '%s\n' "$FINAL_VERDICT"
else
  printf '%s\n' "$OUTPUT"
  FINAL_VERDICT="$CANONICAL"
fi
if printf '%s\n' "$FINAL_VERDICT" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$REWARD_FILE"
  exit 0
fi
exit 1
