#!/bin/bash
set -Eeuo pipefail

reward_file="/logs/verifier/reward.txt"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

output_file="$(mktemp)"
cleanup() {
  rm -f "$output_file"
}
trap cleanup EXIT

status=0
timeout 280s python3 /tests/oracle.py >"$output_file" 2>&1 || status=$?

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true
verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)"

if [ "$status" -eq 0 ] && [ "$verdict_count" -eq 1 ]; then
  verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file")"
else
  printf 'NOTE: verifier wrapper status=%s canonical_verdicts=%s\n' "$status" "$verdict_count"
  verdict='FAIL(correctness)'
fi

printf '%s\n' "$verdict"
if [ "$verdict" = 'PASS(efficient)' ]; then
  printf '1.0\n' > "$reward_file"
fi
