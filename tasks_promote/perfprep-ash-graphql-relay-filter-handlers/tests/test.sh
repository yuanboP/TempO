#!/usr/bin/env bash
set -uo pipefail
tests_dir="${TESTS_DIR:-/tests}"
verifier_dir="${VERIFIER_DIR:-/logs/verifier}"
mkdir -p "$verifier_dir"
printf '0.0\n' > "$verifier_dir/reward.txt"
raw="$(mktemp)"
normalized="$(mktemp)"
trap 'rm -f "$raw" "$normalized"' EXIT

set +e
timeout 240 bash -c 'timeout 180 env MIX_ENV=test mix run "$1/oracle.exs"' _ "$tests_dir" >"$raw" 2>&1
status=$?
set -e

if [ "$status" -ne 0 ]; then
  grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw" >"$normalized" || true
  printf 'note=oracle process failed or timed out (status=%s)\n' "$status" >>"$normalized"
  printf 'FAIL(correctness)\n' >>"$normalized"
else
  verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw" || true)"

  if [ "$verdict_count" -eq 1 ]; then
    cp "$raw" "$normalized"
  else
    grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw" >"$normalized" || true
    printf 'note=oracle emitted %s canonical verdict lines\n' "$verdict_count" >>"$normalized"
    printf 'FAIL(correctness)\n' >>"$normalized"
  fi
fi

cat "$normalized"
last_verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$normalized" | tail -n 1)"

if printf '%s\n' "$last_verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$verifier_dir/reward.txt"
fi
