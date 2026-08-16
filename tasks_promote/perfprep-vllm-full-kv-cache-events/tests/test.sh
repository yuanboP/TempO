#!/bin/bash
set -uo pipefail

logs_dir="${LOGS_DIR:-/logs}"
mkdir -p "$logs_dir/verifier"
printf '0.0\n' > "$logs_dir/verifier/reward.txt"
output_file="$(mktemp)"
app_dir="${APP_DIR:-/app}"
tests_dir="${TESTS_DIR:-/tests}"
trap 'rm -f "$output_file"' EXIT

PYTHONHASHSEED=0 timeout 150s "$app_dir/.venv/bin/python" "$tests_dir/oracle.py" \
    >"$output_file" 2>&1
status=$?
canonical='^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'
verdict_count="$(grep -Ec "$canonical" "$output_file" || true)"

if [ "$status" -eq 124 ]; then
    grep -Ev "$canonical" "$output_file" || true
    printf 'NOTE verifier_timeout=150s\n'
    printf 'FAIL(correctness)\n'
    exit 0
fi

if [ "$status" -ne 0 ]; then
    grep -Ev "$canonical" "$output_file" || true
    printf 'NOTE verifier_exit_status=%s\n' "$status"
    printf 'FAIL(correctness)\n'
    exit 0
fi

if [ "$verdict_count" -ne 1 ]; then
    grep -Ev "$canonical" "$output_file" || true
    printf 'NOTE invalid_verdict_count=%s\n' "$verdict_count"
    printf 'FAIL(correctness)\n'
    exit 0
fi

verdict="$(grep -E "$canonical" "$output_file")"
grep -Ev "$canonical" "$output_file" || true
printf '%s\n' "$verdict"

if [ "$verdict" = 'PASS(efficient)' ]; then
    printf '1.0\n' > "$logs_dir/verifier/reward.txt"
fi
