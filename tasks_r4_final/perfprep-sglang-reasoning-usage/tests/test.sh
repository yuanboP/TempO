#!/usr/bin/env bash
mkdir -p /logs/verifier
set -u

test_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/sglang
printf '0.0\n' > "/logs/verifier/reward.txt"

output_file="$(mktemp)"
status=0
timeout 220 .venv/bin/python "$test_dir/oracle.py" >"$output_file" 2>&1 || status=$?

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true

verdict='FAIL(correctness)'
if [ "$status" -eq 0 ]; then
  candidate_verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" | tail -n 1 || true)"
  case "$candidate_verdict" in
    'PASS(efficient)'|'FAIL(regressed)'|'FAIL(correctness)') verdict="$candidate_verdict" ;;
    *) printf 'note=oracle did not emit a canonical verdict\n' ;;
  esac
else
  printf 'note=oracle process exited with status %s\n' "$status"
fi

printf '%s\n' "$verdict"
if [ "$verdict" = 'PASS(efficient)' ] && printf '%s\n' "$verdict" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "/logs/verifier/reward.txt"
fi

rm -f "$output_file"
