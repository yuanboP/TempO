#!/usr/bin/env bash
set -uo pipefail

REPO_DIR="${REPO_DIR:-/workspace/strawberry}"
REWARD_FILE="/logs/verifier/reward.txt"
RAW_OUTPUT="$(mktemp)"
trap 'rm -f "$RAW_OUTPUT"' EXIT

mkdir -p "$(dirname "$REWARD_FILE")"
printf '0.0\n' > "$REWARD_FILE"

cd "$REPO_DIR" || {
  printf 'NOTE verifier: repository directory is unavailable\n'
  printf 'FAIL(correctness)\n'
  exit 0
}

python /tests/oracle.py >"$RAW_OUTPUT" 2>&1
oracle_status=$?

mapfile -t verdicts < <(grep -xE 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' "$RAW_OUTPUT" || true)
grep -v -xE 'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)' "$RAW_OUTPUT" || true

if [[ $oracle_status -ne 0 || ${#verdicts[@]} -ne 1 ]]; then
  printf 'NOTE verifier: oracle did not emit exactly one canonical verdict\n'
  printf 'FAIL(correctness)\n'
  exit 0
fi

verdict="${verdicts[0]}"
printf '%s\n' "$verdict"
if [[ "$verdict" == 'PASS(efficient)' ]] && grep -qx 'PASS(efficient)' <(printf '%s\n' "$verdict"); then
  printf '1.0\n' > "$REWARD_FILE"
fi
