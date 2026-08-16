#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${REPO_DIR:-/workspace/opentelemetry-go}"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"

output="$(timeout 900s python3 "$SCRIPT_DIR/oracle.py" "$REPO_DIR" 2>&1)"
status=$?
last_line="$(printf '%s\n' "$output" | tail -n 1)"
verdict_count="$(printf '%s\n' "$output" | grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)"

if [[ $status -eq 0 && $verdict_count -eq 1 ]] && printf '%s\n' "$last_line" | grep -qx '^PASS(efficient)$'; then
  printf '%s\n' "$output"
  printf '1.0\n' > "$REWARD_FILE"
elif [[ $status -eq 0 && $verdict_count -eq 1 ]] && printf '%s\n' "$last_line" | grep -Eq '^(FAIL\(regressed\)|FAIL\(correctness\))$'; then
  printf '%s\n' "$output"
else
  printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true
  printf 'note=verifier wrapper rejected status=%s verdict_count=%s last_line=%q\n' "$status" "$verdict_count" "$last_line"
  printf 'FAIL(correctness)\n'
fi
