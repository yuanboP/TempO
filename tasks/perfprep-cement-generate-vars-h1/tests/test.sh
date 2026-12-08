#!/usr/bin/env bash
# Evidence-mode wrapper. Harbor 2.0: ALWAYS (re)write /logs/verifier/reward.txt.
# reward 1.0 only on PASS(efficient); functional evidence => FAIL(correctness) => 0.0;
# perf regression => FAIL(regressed) => 0.0.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO=/workspace/cement
PY="$REPO/.venv/bin/python"
[ -x "$PY" ] || PY=python3
cd "$REPO"
out="$(CEMENT_REPO="$REPO" timeout 480 "$PY" "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
