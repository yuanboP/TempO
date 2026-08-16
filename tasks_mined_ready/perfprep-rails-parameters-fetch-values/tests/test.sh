#!/usr/bin/env bash
set -u

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt

set +e
raw_output=$(timeout 100s bundle exec ruby /tests/oracle.rb 2>&1)
oracle_status=$?
set -e

verdict_pattern='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count=$(printf '%s\n' "$raw_output" | grep -Ec "$verdict_pattern" || true)
normalized_output=$raw_output

if [ "$verdict_count" -eq 1 ]; then
  verdict=$(printf '%s\n' "$raw_output" | grep -E "$verdict_pattern")
  if { [ "$verdict" = 'PASS(efficient)' ] && [ "$oracle_status" -ne 0 ]; } \
    || { [ "$verdict" != 'PASS(efficient)' ] && [ "$oracle_status" -eq 0 ]; }; then
    detail=$(printf '%s\n' "$raw_output" | grep -Ev "$verdict_pattern" || true)
    normalized_output="FAIL(correctness)
NOTE: oracle exit status did not match its verdict"
    if [ -n "$detail" ]; then
      normalized_output="$normalized_output
NOTE: $detail"
    fi
  fi
else
  detail=$(printf '%s\n' "$raw_output" | grep -Ev "$verdict_pattern" || true)
  normalized_output="FAIL(correctness)
NOTE: oracle produced invalid verdict output with status $oracle_status"
  if [ -n "$detail" ]; then
    normalized_output="$normalized_output
NOTE: $detail"
  fi
fi

printf '%s\n' "$normalized_output" | tee /logs/verifier/verifier.log

if [ "$oracle_status" -eq 0 ] \
  && [ "$(printf '%s\n' "$normalized_output" | grep -Ec "$verdict_pattern" || true)" -eq 1 ] \
  && printf '%s\n' "$normalized_output" | grep -qx 'PASS(efficient)'; then
  printf '1.0\n' > /logs/verifier/reward.txt
fi

exit 0
