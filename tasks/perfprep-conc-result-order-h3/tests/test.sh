#!/usr/bin/env bash
set -uo pipefail

if [[ $# -gt 0 ]]; then
    repo_dir="$1"
elif [[ -f "$(pwd)/go.mod" ]]; then
    repo_dir="$(pwd)"
else
    repo_dir="/workspace/conc"
fi
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="/workspace/.tools/go/bin:$PATH"
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

tmp_output="$(mktemp)"
cleanup() { rm -f "$tmp_output"; }
trap cleanup EXIT

if timeout 840s bash -c 'cd "$1" && go run "$2"' _ "$repo_dir" "$script_dir/oracle.go" >"$tmp_output" 2>&1; then
    cat "$tmp_output"
else
    cat "$tmp_output"
    printf 'note=oracle failed to build, crashed, or timed out\n'
    printf 'FAIL(correctness)\n'
    exit 0
fi

verdict="$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$tmp_output" | tail -n 1)"
if [[ "$verdict" == "PASS(efficient)" ]] && [[ "$(tail -n 1 "$tmp_output")" == "PASS(efficient)" ]]; then
    printf '1.0\n' > "$reward_file"
fi
