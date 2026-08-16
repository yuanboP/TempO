#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
output_file=$(mktemp)
timeout 880s python3 /tests/oracle.py 2>&1 | tee "$output_file"
status=${PIPESTATUS[0]}
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
if [[ $verdict_count -eq 0 ]]; then
    if [[ $status -eq 124 ]]; then
        printf '%s\n' 'note: verifier timeout'
    else
        printf 'note: verifier exited without a verdict (status=%s)\n' "$status"
    fi
    printf '%s\n' 'FAIL(correctness)'
    printf '%s\n' 'FAIL(correctness)' >> "$output_file"
fi
pass_count=$(grep -c '^PASS(efficient)$' "$output_file" || true)
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
if [[ $status -eq 0 && $pass_count -eq 1 && $verdict_count -eq 1 ]]; then
    printf '1.0\n' > /logs/verifier/reward.txt
fi
rm -f "$output_file"
exit 0
