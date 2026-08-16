#!/usr/bin/env bash
set -uo pipefail
mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
raw_output=$(mktemp)
final_output=$(mktemp)
trap 'rm -f "$raw_output" "$final_output"' EXIT
cd /app/aiohttp
set +e
timeout 180s python /tests/oracle.py >"$raw_output" 2>&1
status=$?
set -e
last_line=$(tail -n 1 "$raw_output" 2>/dev/null || true)
case "$last_line" in
  'PASS(efficient)'|'FAIL(regressed)'|'FAIL(correctness)') verdict="$last_line" ;;
  *) verdict='FAIL(correctness)' ;;
esac
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" >"$final_output" || true
if [ "$last_line" != "$verdict" ]; then
  printf 'note=oracle wrapper status=%s; canonical verdict missing\n' "$status" >>"$final_output"
fi
printf '%s\n' "$verdict" >>"$final_output"
cat "$final_output"
if [ "$status" -eq 0 ] && tail -n 1 "$final_output" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > /logs/verifier/reward.txt
fi
