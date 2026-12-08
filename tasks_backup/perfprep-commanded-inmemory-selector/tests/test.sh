#!/usr/bin/env bash
set -uo pipefail
repo_dir=${REPO_DIR:-/app/commanded}
task_dir=$(cd "$(dirname "$0")/.." && pwd)
reward_file=${REWARD_FILE:-/app/reward.txt}
printf '0.0\n' > "$reward_file"
output=$(mktemp)
verdict='FAIL(correctness)'
note=
if cd "$repo_dir" 2>/dev/null; then
  if timeout 540s env MIX_ENV=test mix run "$task_dir/tests/oracle.exs" >"$output" 2>&1; then
    candidate=$(tail -n 1 "$output")
    if [[ "$candidate" =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then verdict=$candidate; else note="oracle did not end with one canonical verdict"; fi
  else
    status=$?
    note="oracle command failed with status $status"
  fi
else
  note="repository not found at $repo_dir"
fi
grep -v -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output" || true
if [[ -n "$note" ]]; then printf 'note=%s\n' "$note"; fi
printf '%s\n' "$verdict"
if [[ "$verdict" == 'PASS(efficient)' ]] && grep -qx '^PASS(efficient)$' <<<"$verdict"; then
  printf '1.0\n' > "$reward_file"
fi
rm -f "$output"
