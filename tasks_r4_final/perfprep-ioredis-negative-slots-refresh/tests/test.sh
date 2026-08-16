#!/usr/bin/env bash
set -u

reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

repo_dir="${1:-/app}"
if [[ ! -f "$repo_dir/package.json" ]]; then
  repo_dir="$(pwd)"
fi

output_file="$(mktemp)"
cleanup() {
  rm -f "$output_file"
}
trap cleanup EXIT

oracle_status=0
timeout 150s node "$(dirname "$0")/oracle.js" "$repo_dir" >"$output_file" 2>&1 || oracle_status=$?

verdict=""
while IFS= read -r line; do
  case "$line" in
    PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)) verdict="$line" ;;
    *) printf '%s\n' "$line" ;;
  esac
done < "$output_file"

if [[ $oracle_status -ne 0 ]]; then
  printf 'note=oracle exited with status %s\n' "$oracle_status"
  verdict="FAIL(correctness)"
elif [[ -z "$verdict" ]]; then
  printf 'note=oracle produced no canonical verdict\n'
  verdict="FAIL(correctness)"
fi

printf '%s\n' "$verdict"
if [[ "$verdict" == "PASS(efficient)" ]] && tail -n 1 "$output_file" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$reward_file"
fi
