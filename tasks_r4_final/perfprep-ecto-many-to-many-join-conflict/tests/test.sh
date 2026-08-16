#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
raw_output="$(mktemp)"
final_output="$(mktemp)"
trap 'rm -f "$raw_output" "$final_output"' EXIT

if [[ -n "${HARBOR_WORKDIR:-}" ]]; then
  repo_dir="$HARBOR_WORKDIR"
elif [[ -f /repo/mix.exs ]]; then
  repo_dir=/repo
else
  repo_dir="$PWD"
fi
oracle_file="${HARBOR_ORACLE_FILE:-/tests/oracle.exs}"

set +e
if [[ ! -f "$repo_dir/mix.exs" ]]; then
  printf 'note=repository not found at %s\n' "$repo_dir" > "$raw_output"
  oracle_status=1
elif [[ ! -f "$oracle_file" ]]; then
  printf 'note=oracle not found at %s\n' "$oracle_file" > "$raw_output"
  oracle_status=1
elif ! cd "$repo_dir"; then
  printf 'note=could not enter repository at %s\n' "$repo_dir" > "$raw_output"
  oracle_status=1
else
  timeout --signal=TERM --kill-after=10s 300s env MIX_ENV=test mix run "$oracle_file" >"$raw_output" 2>&1
  oracle_status=$?
fi
set -e

verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" || true)

if [[ "$oracle_status" -eq 0 && "$verdict_count" -eq 1 ]]; then
  cat "$raw_output" > "$final_output"
else
  grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" > "$final_output" || true
  if [[ "$oracle_status" -eq 124 || "$oracle_status" -eq 137 ]]; then
    printf 'note=oracle timed out with status %s\n' "$oracle_status" >> "$final_output"
  else
    printf 'note=oracle wrapper observed status %s and %s verdict lines\n' "$oracle_status" "$verdict_count" >> "$final_output"
  fi
  printf 'FAIL(correctness)\n' >> "$final_output"
fi

cat "$final_output"

if [[ $(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$final_output" || true) -eq 1 ]] &&
   tail -n 1 "$final_output" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > /logs/verifier/reward.txt
fi
