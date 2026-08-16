#!/usr/bin/env bash
set +e

task_home="${HOME:-/root}"
tests_dir=$(cd "$(dirname "$0")" && pwd)
reward_file="$task_home/reward.txt"
printf '0.0\n' > "$reward_file"
binary=/tmp/boost_url_range_oracle
compile_log=/tmp/boost_url_range_compile.log
oracle_log=/tmp/boost_url_range_oracle.log
rm -f "$binary" "$compile_log" "$oracle_log"

cd "$task_home/url" || {
  printf 'note=repository directory is missing\n'
  printf 'FAIL(correctness)\n'
  exit 0
}

timeout 120 g++ -std=c++20 -O2 -DBOOST_URL_NO_LIB=1 \
  -I"$task_home/url/include" -I"$task_home/boost-1.90.0" \
  "$tests_dir/oracle.cpp" \
  "$task_home/url/src/error.cpp" \
  "$task_home/url/src/grammar/error.cpp" \
  "$task_home/url/src/grammar/string_view_base.cpp" \
  "$task_home/url/src/grammar/delim_rule.cpp" \
  -o "$binary" >"$compile_log" 2>&1
compile_status=$?
if [ "$compile_status" -ne 0 ]; then
  if [ "$compile_status" -eq 124 ]; then
    printf 'note=oracle compilation timed out\n'
  else
    printf 'note=oracle compilation failed; see %s\n' "$compile_log"
  fi
  printf 'FAIL(correctness)\n'
  exit 0
fi

timeout 30 "$binary" >"$oracle_log" 2>&1
run_status=$?
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$oracle_log" 2>/dev/null)
last_line=$(tail -n 1 "$oracle_log" 2>/dev/null)

# Print diagnostics without forwarding any verdict, then emit exactly one normalized verdict.
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$oracle_log" 2>/dev/null || true

if [ "$run_status" -ne 0 ] || [ "$verdict_count" -ne 1 ] || ! printf '%s\n' "$last_line" | grep -xEq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
  if [ "$run_status" -eq 124 ]; then
    printf 'note=oracle execution timed out\n'
  elif [ "$run_status" -ne 0 ]; then
    printf 'note=oracle execution failed with status %s\n' "$run_status"
  elif [ "$verdict_count" -ne 1 ]; then
    printf 'note=oracle emitted %s verdict lines instead of one\n' "$verdict_count"
  else
    printf 'note=oracle verdict was not the final output line\n'
  fi
  printf 'FAIL(correctness)\n'
  exit 0
fi

verdict="$last_line"
printf '%s\n' "$verdict"
if printf '%s\n' "$verdict" | grep -xq '^PASS(efficient)$'; then
  printf '1.0\n' > "$reward_file"
fi
exit 0
