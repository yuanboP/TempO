#!/usr/bin/env bash
set -uo pipefail
REPO="${1:-/workspace/koin}"
REWARD_FILE="${REWARD_FILE:-/workspace/reward.txt}"
RESULT_FILE="${RESULT_FILE:-/tmp/koin-oracle-result.txt}"
printf '0.0\n' > "$REWARD_FILE"
rm -f "$RESULT_FILE"
if timeout 780s python3 "$(dirname "$0")/oracle.py" "$REPO" | tee "$RESULT_FILE"; then
    :
else
    status=$?
    if ! tail -n 1 "$RESULT_FILE" 2>/dev/null | grep -xqE '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
        printf 'note=oracle wrapper exited with status %s\n' "$status" | tee -a "$RESULT_FILE"
        printf 'FAIL(correctness)\n' | tee -a "$RESULT_FILE"
    fi
fi
if tail -n 1 "$RESULT_FILE" | grep -xq '^PASS(efficient)$'; then
    printf '1.0\n' > "$REWARD_FILE"
fi
