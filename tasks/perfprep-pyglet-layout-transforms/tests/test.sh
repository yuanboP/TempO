#!/usr/bin/env bash
# Evidence-mode wrapper: always (re)writes /logs/verifier/reward.txt.
# reward 0.0 by default; 1.0 only when the oracle emits PASS(efficient).
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/pyglet
export PYGLET_HEADLESS=1
export EGL_PLATFORM=surfaceless
out="$(timeout 480 python3 "$HERE/oracle.py" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
