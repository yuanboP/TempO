#!/usr/bin/env bash
set -u

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
repo_dir="${REPO_DIR:-/workspace/ash_sql}"
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

output_file="$(mktemp)"
cleanup() { rm -f "$output_file"; }
trap cleanup EXIT

if [ ! -f "$repo_dir/mix.exs" ]; then
  printf '%s\n' "note=repository not found at $repo_dir"
  printf '%s\n' 'FAIL(correctness)'
  exit 0
fi

if [ ! -f "$script_dir/oracle.exs" ]; then
  printf '%s\n' "note=oracle not found at $script_dir/oracle.exs"
  printf '%s\n' 'FAIL(correctness)'
  exit 0
fi

set +e
(
  cd "$repo_dir" || exit 1
  timeout 360s env MIX_ENV=test HEX_OFFLINE=1 mix run "$script_dir/oracle.exs"
) >"$output_file" 2>&1
status=$?
set -e

verdict_count=$(grep -E -c '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true)
last_verdict=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" | tail -n 1 || true)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" || true

if [ "$status" -ne 0 ]; then
  echo "note=oracle process exited with status $status"
  verdict='FAIL(correctness)'
elif [ "$verdict_count" -ne 1 ]; then
  echo "note=oracle emitted $verdict_count canonical verdict lines"
  verdict='FAIL(correctness)'
else
  verdict="$last_verdict"
fi

if [ "$verdict" = 'PASS(efficient)' ]; then
  printf '1.0\n' > "$reward_file"
fi

printf '%s\n' "$verdict"
