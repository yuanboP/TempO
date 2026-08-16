#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt

oracle_output="$(mktemp)"
clean_output="$(mktemp)"
trap 'rm -f "$oracle_output" "$clean_output"' EXIT

timeout 60s php /tests/oracle.php >"$oracle_output" 2>&1
oracle_status=$?

sed -E '/^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$/d' "$oracle_output" >"$clean_output"
cat "$clean_output"

verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$oracle_output" || true)"
verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$oracle_output" | tail -n 1 || true)"

if [[ $oracle_status -ne 0 ]]; then
    if [[ $oracle_status -eq 124 ]]; then
        echo 'note=oracle timed out'
    else
        echo "note=oracle exited with status $oracle_status"
    fi
    verdict='FAIL(correctness)'
elif [[ $verdict_count -ne 1 ]]; then
    echo "note=oracle emitted $verdict_count canonical verdict lines"
    verdict='FAIL(correctness)'
fi

echo "$verdict"

if grep -xq '^PASS(efficient)$' <<<"$verdict"; then
    printf '1.0\n' > /logs/verifier/reward.txt
fi
