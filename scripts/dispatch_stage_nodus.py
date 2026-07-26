"""Dispatch the remaining stage-coding shards to nodus agents.

Each run gets a SHORT goal and the shard bundle as an ATTACHMENT, so the first
prompt stays small and the agent pulls the 200-400KB of trajectory text itself.
The bundle is self-contained (protocol + excerpt + full record stream), because
nodus sandboxes cannot see the local 284MB of logs.

Concurrency is capped at 20 per the workspace rule. Writes data/_stage_nodus_runs.json.
"""
import json, glob, os, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, kindle-alpha-api only (AGENTS.md), maxConcurrency 20
MAX_INFLIGHT = 20

INSTRUCTIONS = (
    "You are a careful research annotator. Follow the attached protocol exactly "
    "and uniformly across every trial. Your final message must be ONLY a JSON "
    "array — no prose, no markdown fence."
)

GOAL = """Read the attached file `{name}.md`. It contains, in order:

1. the full coding protocol (four rules) — follow it exactly;
2. your shard of 7 coding-agent trajectories;
3. for each trial, the complete agent-authored record stream, with item indices
   and stage tags already computed.

Everything you need is in that file. Do not ask for other files.

For each of the 7 trials decide ONE label: the stage at which the agent first
shows visible awareness that a cost is at stake (plan / early / mid / late /
final / none).

Output ONLY a JSON array, one object per trial, in shard order:

[{{"trial": "...", "task": "...", "model": "...", "effort": "...",
   "stage": "plan|early|mid|late|final|none",
   "channel": "reasoning|message|command|diff|none",
   "item": 123, "confidence": "high|low", "evidence": "deciding fragment"}}]

`item` is the index of the deciding record, or -1 when the stage is `none`.
Get it right: the stage is recomputed from it later.
"""


def launch(bundle):
    name = os.path.basename(bundle).replace('.md', '')
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", INSTRUCTIONS,
         "--goal", GOAL.format(name=name),
         "--attach", bundle],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"shard": name, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"shard": name, "error": (r.stdout + r.stderr)[-300:]}


if __name__ == '__main__':
    bundles = sorted(glob.glob('data/stage_bundles/shard_*.md'))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else MAX_INFLIGHT
    bundles = bundles[:limit]
    assert len(bundles) <= MAX_INFLIGHT, 'concurrency cap is 20'
    out = []
    for b in bundles:
        res = launch(b)
        out.append(res)
        print(f"  {res['shard']:14} {res.get('run_id') or res.get('error')}")
    json.dump(out, open('data/_stage_nodus_runs.json', 'w'), indent=1)
    ok = sum(1 for r in out if 'run_id' in r)
    print(f'\nlaunched {ok}/{len(out)} runs')
