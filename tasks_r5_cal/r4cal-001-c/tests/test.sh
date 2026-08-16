#!/usr/bin/env bash
set -uo pipefail

tests_dir=${TESTS_DIR:-/tests}
logs_dir=${LOGS_DIR:-/logs/verifier}
mkdir -p "$logs_dir"
reward="$logs_dir/reward.txt"
raw=/tmp/outline-oracle-output.txt
printf '0.0\n' > "$reward"
rm -f "$raw"

status=0
timeout --signal=KILL 840 python3 "$tests_dir/oracle.py" >"$raw" 2>&1 || status=$?

if [[ -f "$raw" ]]; then
  grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw" || true
fi

verdict='FAIL(correctness)'
if [[ $status -eq 0 ]] && [[ -f "$raw" ]]; then
  canonical_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw" || true)
  last_line=$(tail -n 1 "$raw")
  if [[ $canonical_count -eq 1 ]] && [[ "$last_line" =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then
    verdict=$last_line
  else
    echo 'note: verifier emitted an invalid verdict stream'
  fi
else
  echo "note: verifier process failed or timed out (status $status)"
fi

printf '%s\n' "$verdict"
if [[ "$verdict" == 'PASS(efficient)' ]]; then
  printf '1.0\n' > "$reward"
fi
