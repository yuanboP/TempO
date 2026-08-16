#!/bin/sh
set -u

REWARD_DIR=/logs/verifier
REWARD_FILE="$REWARD_DIR/reward.txt"
RAW_RESULT=/tmp/oracle.raw
NORMALIZED_RESULT=/tmp/oracle.result
mkdir -p "$REWARD_DIR"
printf '0.0\n' > "$REWARD_FILE"

set +e
cd /workspace
timeout 60s env PYTHONPATH=/workspace python /tests/oracle.py > "$RAW_RESULT" 2>&1
status=$?
set -e

verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$RAW_RESULT" || true)
if [ "$status" -eq 0 ] && [ "$verdict_count" -eq 1 ]; then
    cp "$RAW_RESULT" "$NORMALIZED_RESULT"
else
    {
        printf 'FAIL(correctness)\n'
        if [ "$status" -eq 124 ]; then
            printf 'NOTE verifier timed out\n'
        else
            printf 'NOTE verifier failed or emitted a non-canonical verdict (status=%s, verdict_count=%s)\n' "$status" "$verdict_count"
        fi
    } > "$NORMALIZED_RESULT"
fi

cat "$NORMALIZED_RESULT"
normalized_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$NORMALIZED_RESULT" || true)
if [ "$normalized_count" -eq 1 ] && grep -qx 'PASS(efficient)' "$NORMALIZED_RESULT"; then
    printf '1.0\n' > "$REWARD_FILE"
fi
