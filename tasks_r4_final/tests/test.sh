#!/usr/bin/env bash
# Wrapper: runs the oracle and writes the reward.
# reward 1.0 iff the oracle printed PASS(efficient), else 0.0.
set -uo pipefail
cd "$(dirname "$0")"

PHP_BIN="${PHP_BIN:-php}"
REWARD_FILE="${REWARD_FILE:-/app/reward.txt}"

out="$("$PHP_BIN" oracle.php 2>&1)"
printf '%s\n' "$out"

reward=0.0
if printf '%s\n' "$out" | grep -q 'PASS(efficient)'; then
    reward=1.0
fi

echo "$reward" > "$REWARD_FILE"
echo "reward: $reward"
