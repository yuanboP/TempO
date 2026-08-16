#!/bin/bash
set +e
tests_dir="${TESTS_DIR:-/tests}"
logs_dir="${LOGS_DIR:-/logs}"
repo_root="${REPO_ROOT:-/app}"
mkdir -p "$logs_dir/verifier"
printf '0.0\n' > "$logs_dir/verifier/reward.txt"
output_file="$(mktemp)"
if [ -f "$repo_root/httplib.h" ]; then
  (cd "$repo_root" && REPO_ROOT="$repo_root" python3 "$tests_dir/oracle.py") >"$output_file" 2>&1
  oracle_status=$?
else
  printf 'note=httplib.h not found in repository root\nFAIL(correctness)\n' >"$output_file"
  oracle_status=1
fi
verdict_count=$(grep -Ecx '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file")
last_verdict=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" | tail -n 1)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file"
if [ "$verdict_count" -ne 1 ]; then
  echo "note=oracle emitted $verdict_count canonical verdict lines"
  final_verdict='FAIL(correctness)'
elif [ "$oracle_status" -eq 0 ] && [ "$last_verdict" = 'PASS(efficient)' ]; then
  final_verdict='PASS(efficient)'
elif [ "$last_verdict" = 'FAIL(regressed)' ]; then
  final_verdict='FAIL(regressed)'
else
  final_verdict='FAIL(correctness)'
fi
printf '%s\n' "$final_verdict"
if printf '%s\n' "$final_verdict" | grep -qx '^PASS(efficient)$'; then
  printf '1.0\n' > "$logs_dir/verifier/reward.txt"
  rm -f "$output_file"
  exit 0
fi
rm -f "$output_file"
exit 1
