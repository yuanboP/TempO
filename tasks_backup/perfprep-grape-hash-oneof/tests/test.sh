#!/usr/bin/env bash
set -u

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="${REPO_DIR:-/workspace/grape}"
ruby_dir="${TOOLS_DIR:-/workspace/.tools}/portable-ruby"
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
result_file="$(mktemp)"
trap 'rm -f "$result_file"' EXIT

mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

status=0
(
  export PATH="$ruby_dir/bin:$PATH"
  cd "$repo_dir" || exit 125
  timeout 120 bundle exec ruby "$script_dir/oracle.rb"
) >"$result_file" 2>&1 || status=$?

verdict_count="$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$result_file" || true)"
verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$result_file" | tail -n 1 || true)"

grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$result_file" || true

if [[ "$status" -ne 0 || "$verdict_count" -ne 1 || -z "$verdict" ]]; then
  printf 'note=oracle wrapper failure status=%s verdict_count=%s\n' "$status" "$verdict_count"
  verdict='FAIL(correctness)'
fi

if [[ "$verdict" == 'PASS(efficient)' ]]; then
  printf '1.0\n' > "$reward_file"
fi

printf '%s\n' "$verdict"
