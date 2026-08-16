#!/bin/sh
set -u

REWARD_DIR=/logs/verifier
REWARD_FILE="$REWARD_DIR/reward.txt"
mkdir -p "$REWARD_DIR"
printf '0.0\n' > "$REWARD_FILE"

output=$(timeout 120s python /tests/oracle.py 2>&1)
status=$?
canonical=$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
count=$(printf '%s\n' "$canonical" | grep -c . || true)
notes=$(printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)

if [ -n "$notes" ]; then
    printf '%s\n' "$notes"
fi

if [ "$status" -eq 0 ] && [ "$count" -eq 1 ]; then
    verdict=$canonical
else
    printf 'note: oracle process status=%s canonical_verdicts=%s\n' "$status" "$count"
    verdict='FAIL(correctness)'
fi

printf '%s\n' "$verdict"
if printf '%s\n' "$verdict" | grep -qx 'PASS(efficient)'; then
    printf '1.0\n' > "$REWARD_FILE"
fi
