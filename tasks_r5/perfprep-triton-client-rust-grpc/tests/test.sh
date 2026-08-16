#!/usr/bin/env bash
set -u

reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
printf '0.0\n' > "$reward_file"

verdict_file=$(mktemp)
cleanup() { rm -f "$verdict_file"; }
trap cleanup EXIT

if timeout 840s python3 /tests/oracle.py > "$verdict_file"; then
    :
else
    printf 'FAIL(correctness)\n' > "$verdict_file"
    printf 'note: verifier process failed or timed out\n'
fi

cat "$verdict_file"
if grep -qx 'PASS(efficient)' "$verdict_file" && [ "$(wc -l < "$verdict_file")" -eq 1 ]; then
    printf '1.0\n' > "$reward_file"
fi
