#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
log_file="$(mktemp /tmp/doctest-oracle-log.XXXXXX)"
trap 'rm -f "$log_file"' EXIT

status=0
timeout 600s python3 /tests/oracle.py >"$log_file" 2>&1 || status=$?
verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$log_file" || true)"
last_line="$(tail -n 1 "$log_file" 2>/dev/null || true)"
if [[ "$status" -ne 0 || "$verdict_count" -ne 1 || ! "$last_line" =~ ^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$ ]]; then
    sed -i -E '/^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$/d' "$log_file"
    printf 'note=oracle wrapper normalized status=%s verdict_count=%s\n' "$status" "$verdict_count" >>"$log_file"
    printf 'FAIL(correctness)\n' >>"$log_file"
fi

cat "$log_file"
if tail -n 1 "$log_file" | grep -xq '^PASS(efficient)$'; then
    printf '1.0\n' > /logs/verifier/reward.txt
fi
