#!/usr/bin/env bash
set -u
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

captured="$(mktemp)"
cleanup() { rm -f "$captured"; }
trap cleanup EXIT

oracle="/tests/oracle.py"
if [[ ! -f "$oracle" ]]; then
  oracle="$(cd "$(dirname "$0")" && pwd)/oracle.py"
fi

status=0
timeout 840 python3 "$oracle" >"$captured" 2>&1 || status=$?
mapfile -t verdicts < <(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$captured" || true)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$captured" || true

verdict="FAIL(correctness)"
if [[ $status -eq 0 && ${#verdicts[@]} -eq 1 ]]; then
  verdict="${verdicts[0]}"
elif [[ $status -eq 124 ]]; then
  echo "note=oracle wrapper timed out after 840 seconds"
else
  echo "note=oracle exited with status $status or emitted ${#verdicts[@]} verdict lines"
fi

if [[ "$verdict" == "PASS(efficient)" ]]; then
  printf '1.0\n' > "$reward_file"
fi
printf '%s\n' "$verdict"
