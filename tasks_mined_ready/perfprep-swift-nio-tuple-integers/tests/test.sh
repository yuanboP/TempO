#!/usr/bin/env bash
set -u
mkdir -p /logs/verifier
reward=/logs/verifier/reward.txt
output=/logs/verifier/oracle-output.txt
printf '%s\n' '0.0' > "$reward"
if timeout 850s python3 /tests/oracle.py >"$output" 2>&1; then
    :
else
    status=$?
    printf 'NOTE: oracle process failed with status %s\n' "$status" > "$output"
    printf '%s\n' 'FAIL(correctness)' >> "$output"
fi
cat "$output"
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output" || true)
pass_count=$(grep -Ec '^PASS\(efficient\)$' "$output" || true)
if [ "$verdict_count" -eq 1 ] && [ "$pass_count" -eq 1 ]; then
    printf '%s\n' '1.0' > "$reward"
fi
