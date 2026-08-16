#!/bin/bash
set -uo pipefail

log_dir="${LOGS_DIR:-/logs}/verifier"
mkdir -p "$log_dir"
echo '0.0' > "$log_dir/reward.txt"
raw_log="$log_dir/oracle.raw.log"
clean_log="$log_dir/oracle.log"

status=0
timeout 900s python3 /tests/oracle.py >"$raw_log" 2>&1 || status=$?

canonical='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count="$(grep -E -c "$canonical" "$raw_log" || true)"
verdict="$(grep -E "$canonical" "$raw_log" | tail -n 1 || true)"
grep -E -v "$canonical" "$raw_log" >"$clean_log" || true
cat "$clean_log"

if [[ "$status" -ne 0 || "$verdict_count" -ne 1 || -z "$verdict" ]]; then
    echo "note=oracle wrapper status=$status canonical_verdicts=$verdict_count"
    verdict='FAIL(correctness)'
fi

echo "$verdict"
if grep -x '^PASS(efficient)$' <<<"$verdict" >/dev/null; then
    echo '1.0' > "$log_dir/reward.txt"
fi
