#!/bin/sh
set -u
unset PYTHONPATH

app_dir=${APP_DIR:-/app}
tests_dir=${TESTS_DIR:-/tests}
logs_dir=${LOGS_DIR:-/logs/verifier}
mkdir -p "$logs_dir"
printf '0.0\n' > "$logs_dir/reward.txt"
raw_log=/tmp/starlette-session-oracle.raw.log
final_log=/tmp/starlette-session-oracle.log
rm -f "$raw_log" "$final_log"

cd "$app_dir"
timeout 330s .venv/bin/python "$tests_dir/oracle.py" >"$raw_log" 2>&1
status=$?
verdict_count=$(grep -xEc '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_log" || true)

if [ "$status" -eq 0 ] && [ "$verdict_count" -eq 1 ] && tail -n 1 "$raw_log" | grep -xEq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
    cp "$raw_log" "$final_log"
else
    grep -xEv '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$raw_log" > "$final_log" || true
    printf 'note=wrapper normalized status=%s verdict_count=%s\n' "$status" "$verdict_count" >> "$final_log"
    printf 'FAIL(correctness)\n' >> "$final_log"
fi

cat "$final_log"
if [ "$status" -eq 0 ] && tail -n 1 "$final_log" | grep -xq '^PASS(efficient)$'; then
    printf '1.0\n' > "$logs_dir/reward.txt"
fi

exit 0
