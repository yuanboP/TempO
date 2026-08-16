#!/usr/bin/env bash
set -uo pipefail

tests_dir="${TESTS_DIR:-/tests}"
verifier_log_dir="${VERIFIER_LOG_DIR:-/logs/verifier}"
mkdir -p "$verifier_log_dir"
printf '0.0\n' > "$verifier_log_dir/reward.txt"
raw_output="$(mktemp)"
final_verdict="$(mktemp)"

timeout 90s python "$tests_dir/oracle.py" >"$raw_output" 2>&1
status=$?

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" || true
verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" || true)"
verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" | tail -n 1 || true)"

if [[ "$status" -eq 124 ]]; then
    echo 'note=oracle wrapper timeout after 90 seconds'
    verdict='FAIL(correctness)'
elif [[ "$status" -ne 0 ]]; then
    echo "note=oracle process exited with status $status"
    verdict='FAIL(correctness)'
elif [[ "$verdict_count" -ne 1 ]]; then
    echo "note=oracle emitted $verdict_count canonical verdict lines"
    verdict='FAIL(correctness)'
fi

printf '%s\n' "$verdict" | tee "$final_verdict"
if tail -n 1 "$final_verdict" | grep -qx '^PASS(efficient)$'; then
    printf '1.0\n' > "$verifier_log_dir/reward.txt"
fi

rm -f "$raw_output" "$final_verdict"
