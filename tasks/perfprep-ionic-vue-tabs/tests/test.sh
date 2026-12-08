#!/usr/bin/env bash
# Evidence-mode wrapper. Harbor 2.0: always (re)write /logs/verifier/reward.txt.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/ionic-framework
# Pick up the pinned Node 10 toolchain provisioned by setup.sh.
[ -f /workspace/ionic-framework/.task-env ] && source /workspace/ionic-framework/.task-env
out="$(timeout 480 node "$HERE/oracle.js" /workspace/ionic-framework 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
