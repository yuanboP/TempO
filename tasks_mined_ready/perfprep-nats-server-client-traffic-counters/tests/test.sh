#!/usr/bin/env bash
set -u

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt

set +e
output="$(timeout 570s python3 /tests/oracle.py /app 2>&1)"
status=$?
set -e

notes="$(printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
if [[ -n "$notes" ]]; then
  printf '%s\n' "$notes"
fi

verdict_count="$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
if [[ $status -eq 124 ]]; then
  printf '%s\n' 'NOTE: verifier timeout'
  verdict='FAIL(correctness)'
elif [[ $status -ne 0 ]]; then
  printf 'NOTE: verifier exited with status %d\n' "$status"
  verdict='FAIL(correctness)'
elif [[ "$verdict_count" -ne 1 ]]; then
  printf 'NOTE: verifier emitted %s canonical verdicts\n' "$verdict_count"
  verdict='FAIL(correctness)'
else
  verdict="$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$')"
fi

printf '%s\n' "$verdict"
if [[ "$verdict" == 'PASS(efficient)' ]]; then
  printf '1.0\n' > /logs/verifier/reward.txt
fi
