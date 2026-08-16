#!/bin/sh
set -u

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
output_file=$(mktemp)
trap 'rm -f "$output_file"' EXIT

if timeout 90s python /tests/oracle.py >"$output_file" 2>&1; then
    verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
    if [ "$verdict_count" -eq 1 ]; then
        cat "$output_file"
        if grep -qx 'PASS(efficient)' "$output_file"; then
            printf '1.0\n' > /logs/verifier/reward.txt
        fi
    else
        printf 'NOTE verifier emitted %s canonical verdict lines\n' "$verdict_count"
        printf 'FAIL(correctness)\n'
    fi
else
    status=$?
    printf 'NOTE verifier failed or timed out with status %s\n' "$status"
    printf 'FAIL(correctness)\n'
fi
