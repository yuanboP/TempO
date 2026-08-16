#!/usr/bin/env bash
set -u

export PATH=/workspace/.tools/go/bin:/usr/local/go/bin:/usr/local/bin:/usr/bin:/bin

reward=/logs/verifier/reward.txt
mkdir -p "$(dirname "$reward")"
printf '0.0\n' >"$reward"

output=$(timeout 360s python3 /tests/oracle.py 2>&1)
status=$?

verdict_count=$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
last_line=$(printf '%s\n' "$output" | tail -n 1)

if [[ $status -eq 124 ]]; then
  printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
  printf 'note=oracle wrapper timed out\n'
  printf 'FAIL(correctness)\n'
elif [[ $verdict_count -ne 1 || ! "$last_line" =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then
  printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
  printf 'note=oracle did not emit exactly one final canonical verdict (status=%s)\n' "$status"
  printf 'FAIL(correctness)\n'
else
  printf '%s\n' "$output"
fi

if tail -n 1 < <(printf '%s\n' "$output") | grep -xq '^PASS(efficient)$' && [[ $status -eq 0 && $verdict_count -eq 1 ]]; then
  printf '1.0\n' >"$reward"
fi
