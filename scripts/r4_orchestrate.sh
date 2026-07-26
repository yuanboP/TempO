#!/usr/bin/env bash
# Background R4 orchestrator: every ~4 min harvest builds, normalize, re-analyze
# calibration graduates. Logs to /tmp/r4_orch.log. Does NOT launch new calibration
# (that's decided manually to control Modal capacity).
cd "$(dirname "$0")/.."
for i in $(seq 1 90); do
  python3 scripts/r4_harvest_retry.py --no-retry > /tmp/r4_h.out 2>&1
  python3 scripts/r4_normalize.py > /tmp/r4_n.out 2>&1
  mat=$(ls -d tasks_r4/perfprep-*/environment/Dockerfile 2>/dev/null | wc -l | tr -d ' ')
  cal=$(find jobs/r4-cal* -name reward.txt 2>/dev/null | wc -l | tr -d ' ')
  python3 scripts/r4_cal_analyze.py > /tmp/r4_ca.out 2>&1
  grad=$(grep GRADUATED /tmp/r4_ca.out | grep -o '[0-9]*' | head -1)
  echo "$(date +%H:%M) normalized=$mat cal_rewarded=$cal graduated=$grad"
  sleep 240
done
