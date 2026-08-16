#!/usr/bin/env bash
set -u

tests_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="${REPO_DIR:-/app/fastify}"
reward_file="${REWARD_FILE:-$tests_dir/reward.txt}"
output_file="$(mktemp)"
trap 'rm -f "$output_file"' EXIT

printf '0.0\n' > "$reward_file"

if timeout 75s env REPO_DIR="$repo_dir" node "$tests_dir/oracle.js" >"$output_file" 2>&1; then
  :
else
  status=$?
  if ! grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file"; then
    printf 'note=oracle wrapper exited with status %s\n' "$status" >> "$output_file"
    printf 'FAIL(correctness)\n' >> "$output_file"
  fi
fi

cat "$output_file"
last_verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" | tail -n 1)"
verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file")"

if [[ "$verdict_count" == "1" ]] && grep -qx '^PASS(efficient)$' <<<"$last_verdict"; then
  printf '1.0\n' > "$reward_file"
fi
