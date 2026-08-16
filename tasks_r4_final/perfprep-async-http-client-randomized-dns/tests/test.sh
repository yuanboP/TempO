#!/usr/bin/env bash
mkdir -p /logs/verifier
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="${TASK_REPO:-/workspace/async-http-client}"
printf '0.0\n' > "/logs/verifier/reward.txt"
output="$(timeout 840s python3 "$SCRIPT_DIR/oracle.py" "$REPO" 2>&1)"
status=$?
printf '%s\n' "$output"
verdict_count="$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"
if [ "$verdict_count" -eq 0 ]; then
  printf 'note=oracle exited without a canonical verdict (status=%s)\n' "$status"
  printf 'FAIL(correctness)\n'
  exit 1
fi
last_verdict="$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' | tail -n 1)"
if [ "$verdict_count" -eq 1 ] && [ "$status" -eq 0 ] && printf '%s\n' "$last_verdict" | grep -qx '^PASS(efficient)$'; then
  printf '1.0\n' > "/logs/verifier/reward.txt"
  exit 0
fi
exit 1
