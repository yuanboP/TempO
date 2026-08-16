#!/bin/bash
set -u
mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
log=$(mktemp)
status=0
timeout 150s python /tests/oracle.py >"$log" 2>&1 || status=$?
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$log" || true)
if [ "$verdict_count" -ne 1 ]; then
    if [ "$status" -eq 124 ]; then
        printf 'note: verifier timed out\n'
    else
        printf 'note: verifier failed to produce one canonical verdict (exit %s)\n' "$status"
    fi
    printf 'FAIL(correctness)\n'
    exit 0
fi
cat "$log"
if grep -qx 'PASS(efficient)' "$log"; then
    printf '1.0\n' > /logs/verifier/reward.txt
fi
exit 0
