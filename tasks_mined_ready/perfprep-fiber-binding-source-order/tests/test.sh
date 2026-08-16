#!/usr/bin/env bash
set -uo pipefail

tests_dir=$(cd "$(dirname "$0")" && pwd)
reward_file=${REWARD_FILE:-/logs/verifier/reward.txt}
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

set +e
output=$(timeout 360s python3 "$tests_dir/oracle.py" 2>&1)
status=$?
set +e

clean=$(printf '%s\n' "$output" | grep -v -x -E 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' || true)
if [ -n "$clean" ]; then
  printf '%s\n' "$clean"
fi

verdict='FAIL(correctness)'
if [ "$status" -eq 0 ]; then
  candidate=$(printf '%s\n' "$output" | grep -x -E 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' | tail -n 1 || true)
  count=$(printf '%s\n' "$output" | grep -c -x -E 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' || true)
  last=$(printf '%s\n' "$output" | awk 'NF { line=$0 } END { print line }')
  if [ "$count" -eq 1 ] && [ "$candidate" = "$last" ]; then
    verdict=$candidate
  else
    printf 'note=oracle did not emit exactly one final canonical verdict\n'
  fi
else
  printf 'note=oracle process failed or timed out (status=%s)\n' "$status"
fi

printf '%s\n' "$verdict"
last_verdict=$(printf '%s\n' "$verdict" | tail -n 1)
if printf '%s\n' "$last_verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$reward_file"
fi
