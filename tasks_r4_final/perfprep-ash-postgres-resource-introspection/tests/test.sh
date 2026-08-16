#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
printf '0.0\n' > reward.txt
log_file=$(mktemp)
runner=$(mktemp)
cat > "$runner" <<'INNER'
#!/usr/bin/env bash
set -euo pipefail
timeout 150 mix compile
timeout 60 mix run tests/oracle.exs
INNER
chmod +x "$runner"
timeout 240 "$runner" >"$log_file" 2>&1
status=$?
verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$log_file" || true)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$log_file" || true
if [[ "$status" -eq 0 && "$verdict_count" -eq 1 ]]; then
  verdict=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$log_file")
else
  printf 'note=verifier command failed, timed out, or emitted %s verdicts; status=%s\n' "$verdict_count" "$status"
  verdict='FAIL(correctness)'
fi
printf '%s\n' "$verdict"
if grep -qx '^PASS(efficient)$' <<<"$verdict"; then
  printf '1.0\n' > reward.txt
fi
exit 0
