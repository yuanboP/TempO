#!/usr/bin/env bash
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
set -uo pipefail
export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
repo_dir="${1:-/workspace/actix-web}"
tests_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
reward_file="${REWARD_FILE:-$tests_dir/reward.txt}"
output_file="$(mktemp)"
trap 'rm -f "$output_file"' EXIT
printf '0.0\n' > "$reward_file"
verdict="FAIL(correctness)"
note=""
if timeout 840s python3 "$tests_dir/oracle.py" "$repo_dir" >"$output_file" 2>&1; then
  pass_count="$(grep -c -x 'PASS(efficient)' "$output_file" || true)"
  regressed_count="$(grep -c -x 'FAIL(regressed)' "$output_file" || true)"
  correctness_count="$(grep -c -x 'FAIL(correctness)' "$output_file" || true)"
  count=$((pass_count + regressed_count + correctness_count))
  if [[ "$count" -eq 1 ]]; then
    [[ "$pass_count" -eq 1 ]] && verdict="PASS(efficient)"
    [[ "$regressed_count" -eq 1 ]] && verdict="FAIL(regressed)"
  else
    note="oracle emitted $count canonical verdict lines"
  fi
else
  note="oracle launcher failed with status $?"
fi
grep -E '^(metric|control|note)=' "$output_file" 2>/dev/null || true
[[ -n "$note" ]] && printf 'note=%s\n' "$note"
[[ "$verdict" == "PASS(efficient)" ]] && printf '1.0\n' > "$reward_file"
printf '%s\n' "$verdict"
