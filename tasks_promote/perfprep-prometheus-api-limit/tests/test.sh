#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
output=$(mktemp)
cleaned=$(mktemp)
trap 'rm -f "$output" "$cleaned"' EXIT

timeout 840s python3 "$script_dir/oracle.py" >"$output" 2>&1
status=$?
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output" || true)
last_line=$(tail -n 1 "$output")

if [[ $status -ne 0 || $verdict_count -ne 1 || ! $last_line =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then
  grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output" >"$cleaned" || true
  cat "$cleaned"
  printf 'note=verifier wrapper recovered from timeout, crash, or malformed verdict output\n'
  printf 'FAIL(correctness)\n'
  exit 0
fi

cat "$output"
if grep -xq '^PASS(efficient)$' <<<"$last_line"; then
  printf '1.0\n' > /logs/verifier/reward.txt
fi

exit 0
