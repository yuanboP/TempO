#!/bin/bash
set -u
mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
output_file=$(mktemp)
if timeout 150s python /tests/oracle.py >"$output_file" 2>&1; then
    :
else
    printf '%s\n' 'verifier-note: oracle process failed or timed out' >"$output_file"
    printf '%s\n' 'FAIL(correctness)' >>"$output_file"
fi
cat "$output_file"
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
if [ "$verdict_count" -eq 1 ] && grep -Eq '^PASS\(efficient\)$' "$output_file"; then
    printf '1.0\n' > /logs/verifier/reward.txt
fi
rm -f "$output_file"
exit 0
