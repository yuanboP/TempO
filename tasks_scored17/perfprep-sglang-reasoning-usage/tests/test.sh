#!/usr/bin/env bash
set -u

test_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/sglang
# harbor reads the reward from /logs/verifier/reward.txt. Writing it to
# /workspace meant the oracle printed its verdict and the trial still ended in
# RewardFileNotFoundError, which looks like the task failing rather than the
# reward landing in the wrong directory.
REWARD=/logs/verifier/reward.txt; mkdir -p /logs/verifier
printf '0.0\n' > "$REWARD"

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
  printf '1.0\n' > "$REWARD"
fi

rm -f "$output_file"
