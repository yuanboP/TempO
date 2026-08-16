#!/usr/bin/env bash
set -uo pipefail

reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

oracle="$(cd "$(dirname "$0")" && pwd)/oracle.py"
output="$(mktemp)"
trap 'rm -f "$output"' EXIT

timeout 250s python3 "$oracle" >"$output" 2>&1
status=$?

verdict_pattern='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count="$(grep -Ec "$verdict_pattern" "$output" || true)"

if [[ "$status" -eq 124 ]]; then
  grep -Ev "$verdict_pattern" "$output" || true
  printf 'note=oracle timed out\n'
  printf 'FAIL(correctness)\n'
  exit 0
fi

if [[ "$status" -ne 0 || "$verdict_count" -ne 1 ]]; then
  grep -Ev "$verdict_pattern" "$output" || true
  printf 'note=oracle exited unexpectedly or emitted %s verdict lines\n' "$verdict_count"
  printf 'FAIL(correctness)\n'
  exit 0
fi

cat "$output"
last_verdict="$(grep -E "$verdict_pattern" "$output" | tail -n 1)"
if printf '%s\n' "$last_verdict" | grep -qx '^PASS(efficient)$'; then
  printf '1.0\n' > "$reward_file"
fi
