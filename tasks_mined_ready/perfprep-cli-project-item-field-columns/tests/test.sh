#!/usr/bin/env bash
set +e

logs_dir="${LOGS_DIR:-/logs/verifier}"
tests_dir="${TESTS_DIR:-/tests}"
mkdir -p "$logs_dir"
printf '0.0
' > "$logs_dir/reward.txt"

output="$(timeout 300s python3 "$tests_dir/oracle.py" 2>&1)"
status=$?
canonical='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count="$(printf '%s
' "$output" | grep -E -c "$canonical")"
verdict="$(printf '%s
' "$output" | grep -E "$canonical" | tail -n 1)"
printf '%s
' "$output" | grep -E -v "$canonical"

if [ "$status" -ne 0 ]; then
  printf 'note=oracle wrapper exited with status %s
' "$status"
  verdict='FAIL(correctness)'
elif [ "$verdict_count" -ne 1 ]; then
  printf 'note=oracle emitted %s canonical verdict lines; expected exactly one
' "$verdict_count"
  verdict='FAIL(correctness)'
fi

if printf '%s
' "$verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0
' > "$logs_dir/reward.txt"
fi
printf '%s
' "$verdict"
