#!/usr/bin/env bash
# Evidence-mode wrapper. Harbor 2.0: ALWAYS (re)write /logs/verifier/reward.txt.
# reward 1.0 only on PASS(efficient). oracle.sh itself distinguishes FAIL(correctness)
# (build/correctness/checksum) from FAIL(regressed) (ratio > 1.30). The oracle builds
# BOTH the candidate and a careful reference (two .NET builds), so allow generous time
# while staying under the 600s verifier cap.
set -uo pipefail
R=/logs/verifier/reward.txt; mkdir -p /logs/verifier
echo "0.0" > "$R"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd /workspace/nodatime
TMPR="$(mktemp)"
out="$(REWARD_FILE="$TMPR" \
       CANDIDATE_REPO=/workspace/nodatime \
       BASELINE_TARBALL=/opt/nodatime-before.tar.gz \
       REFERENCE_CAREFUL="$HERE/reference_careful.sh" \
       timeout 540 bash "$HERE/oracle.sh" 2>&1)"; code=$?
printf '%s\n' "$out"
if printf '%s' "$out" | grep -q "PASS(efficient)"; then echo "1.0" > "$R"; fi
echo "reward=$(cat "$R") exit=$code" >&2
exit 0
