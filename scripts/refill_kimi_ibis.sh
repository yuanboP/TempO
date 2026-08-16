#!/usr/bin/env bash
# Refill the one Kimi ablation task whose first attempt hung: the agent started
# and then produced nothing for 58 minutes, so the trial was removed rather than
# scored. Runs only that task, into the same job directory.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
job=loc-kimi-high-17
task=perfprep-ibis-pyarrow-dataset-loc
tmp=/tmp/kimi_ibis_pool
rm -rf "$tmp"; mkdir -p "$tmp"
ln -s "$PWD/tasks_loc_17/$task" "$tmp/$task"
harbor run -p "$tmp" -e modal -n 1 -o /tmp/kimi_ibis_out --job-name refill \
  -a scripts.agents.kimi_code:KimiCode -m kimi-k3 \
  --ak reasoning_effort=high \
  --ak base_url=https://pangyuanbo--cliproxy-gemma-serve.modal.run/v1 \
  --ak api_key=sk-cliproxy-gemma \
  > /tmp/kimi_ibis.log 2>&1
d=$(ls -d /tmp/kimi_ibis_out/refill/perfprep-*__* 2>/dev/null | head -1)
if [ -n "$d" ] && [ -f "$d/result.json" ]; then
  cp -R "$d" "jobs/$job/"
  echo "refilled -> jobs/$job/$(basename "$d")"
else
  echo "refill produced no result; job stays at $(ls jobs/$job/perfprep-*__*/result.json | wc -l | tr -d ' ')/17"
fi
