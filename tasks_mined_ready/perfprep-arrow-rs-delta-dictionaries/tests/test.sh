#!/bin/bash
set -u
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"
output="$(timeout 900 python3 "$SCRIPT_DIR/oracle.py" 2>&1)"
status=$?
verdict_count="$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
last_line="$(printf '%s\n' "$output" | tail -n 1)"
if [ "$status" -ne 0 ] || [ "$verdict_count" -ne 1 ] || ! printf '%s\n' "$last_line" | grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
  printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true
  printf 'note=oracle wrapper failure status=%s verdict_count=%s\n' "$status" "$verdict_count"
  printf 'FAIL(correctness)\n'
  exit 0
fi
printf '%s\n' "$output"
if printf '%s\n' "$last_line" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$REWARD_FILE"
fi
exit 0
