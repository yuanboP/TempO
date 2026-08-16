#!/usr/bin/env bash
set -u
export PATH=/workspace/.tools/go1.24.4/bin:$PATH

reward_file=${REWARD_FILE:-/logs/verifier/reward.txt}
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

oracle_dir=$(cd "$(dirname "$0")" && pwd)
output=$(cd /workspace/badger && timeout 700s python3 "$oracle_dir/oracle.py" 2>&1)
status=$?

printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true
verdicts=$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
verdict=$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' | tail -n 1 || true)

if [[ $status -ne 0 || $verdicts -ne 1 ]]; then
  printf 'note=oracle wrapper failure status=%s verdict_count=%s\n' "$status" "$verdicts"
  verdict='FAIL(correctness)'
fi

if printf '%s\n' "$verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$reward_file"
fi

printf '%s\n' "$verdict"
