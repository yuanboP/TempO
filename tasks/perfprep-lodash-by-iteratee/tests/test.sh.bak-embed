#!/usr/bin/env bash
# Deterministic oracle for differenceBy/intersectionBy perf-prep.
# efficient (SetCache): <=500k iteratee calls AND median <=1000ms -> reward 1.0
# naive: >5M call-abort OR O(n^2) membership (median>1000ms / >480s) -> FAIL(regressed) -> 0.0
# functionalTests throw -> FAIL(correctness) (NOT regressed) -> 0.0
# Harbor 2.0: ALWAYS (re)write /logs/verifier/reward.txt on every path.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
tmp="$(mktemp)"; err="$(mktemp)"
trap 'rm -f "$tmp" "$err"' EXIT
base64 -d <<'ORACLE_DATA' | gzip -dc > "$tmp"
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
ORACLE_DATA
timeout 480 node "$tmp" 2>"$err"; code=$?
cat "$err" >&2
if [ "$code" -eq 0 ]; then
  echo "1.0" > "$R"
elif [ "$code" -eq 124 ]; then
  if grep -q "MARK:FUNCTIONAL_OK" "$err"; then
    echo '{"verdict":"FAIL(regressed)","reason":"benchmark exceeded 480s after functional tests passed -> O(n^2), no SetCache membership"}'
  else
    echo '{"verdict":"ERROR(correctness)","reason":"functional tests hung before completing"}'
  fi
fi
echo "reward=$(cat "$R")" >&2
exit 0
