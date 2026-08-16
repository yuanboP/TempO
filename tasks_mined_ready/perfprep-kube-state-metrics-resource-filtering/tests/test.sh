#!/usr/bin/env bash
mkdir -p /logs/verifier
set +e
mkdir -p /reward
printf '0.0\n' > "/logs/verifier/reward.txt"
output_file="$(mktemp)"
timeout 270s python3 /tests/oracle.py >"$output_file" 2>&1
runner_status=$?
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" 2>/dev/null)

if [ "$runner_status" -ne 0 ] || [ "$verdict_count" -ne 1 ]; then
    grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" 2>/dev/null || true
    if [ "$runner_status" -eq 124 ]; then
        echo "NOTE: verifier wrapper timed out"
    else
        echo "NOTE: verifier wrapper failed to produce one canonical verdict"
    fi
    echo "FAIL(correctness)"
    rm -f "$output_file"
    exit 0
fi

cat "$output_file"
if grep -qx 'PASS(efficient)' "$output_file"; then
    printf '1.0\n' > "/logs/verifier/reward.txt"
fi
rm -f "$output_file"
exit 0
