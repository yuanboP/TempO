#!/usr/bin/env bash
set -u

reward_dir="${HARBOR_REWARD_DIR:-/logs/verifier}"
mkdir -p "$reward_dir"
reward_file="$reward_dir/reward.txt"
printf '0.0\n' > "$reward_file"

repo_dir=/workspace/broadway
oracle_path="$(cd "$(dirname "$0")" && pwd)/oracle.exs"
raw_output="$(mktemp)"
clean_output="$(mktemp)"
trap 'rm -f "$raw_output" "$clean_output"' EXIT

status=0
timeout 480s bash -c 'cd "$1" && MIX_ENV=test mix compile && MIX_ENV=test mix run --no-compile "$2"' _ "$repo_dir" "$oracle_path" >"$raw_output" 2>&1 || status=$?

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" > "$clean_output" || true
cat "$clean_output"

verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" || true)"
verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_output" | tail -n 1 || true)"

if [ "$status" -ne 0 ]; then
  printf 'note=oracle process failed or timed out with status %s\n' "$status"
  verdict='FAIL(correctness)'
elif [ "$verdict_count" -ne 1 ]; then
  printf 'note=oracle emitted %s canonical verdict lines; expected exactly one\n' "$verdict_count"
  verdict='FAIL(correctness)'
fi

printf '%s\n' "$verdict"

if tail -n 1 "$raw_output" | grep -x '^PASS(efficient)$' >/dev/null && [ "$verdict" = 'PASS(efficient)' ]; then
  printf '1.0\n' > "$reward_file"
fi
