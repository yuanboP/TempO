"""Harvest round-2 mining: poll each run, extract the JSON-array of candidate commits from
finalOutput, write flattened candidates to data/round2_candidates.jsonl."""
import json, subprocess, os, time

def getrun(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=40, env={**os.environ})
    try: return json.loads(r.stdout).get("run", json.loads(r.stdout))
    except Exception: return {}

def extract_array(text):
    a = text.find("["); b = text.rfind("]")
    if a < 0 or b <= a: return None
    try: return json.loads(text[a:b+1])
    except Exception: return None

manifest = [json.loads(l) for l in open("data/manifest_round2.jsonl") if "run_id" in json.loads(l)]
counts, cands = {}, []
for m in manifest:
    run = getrun(m["run_id"]); st = run.get("status", "?")
    counts[st] = counts.get(st, 0) + 1
    if st not in ("completed", "failed"): continue
    arr = extract_array(run.get("finalOutput") or "")
    if arr:
        for c in arr:
            c["_repo"] = m["repo"]; cands.append(c)

print("status:", counts)
print(f"候选 commit 总数: {len(cands)}  (来自 {len(set(c.get('_repo') for c in cands))} 库)")
with open("data/round2_candidates.jsonl", "w") as f:
    for c in cands: f.write(json.dumps(c) + "\n")
# per-repo count + subtlety filter
from collections import Counter
byrepo = Counter(c.get("_repo") for c in cands)
strong = [c for c in cands if c.get("derivable_from_before","").startswith("yes")
          and c.get("part_of_flagship_refactor")=="no" and c.get("self_contained","").startswith("yes")]
print(f"强候选(derivable=yes + 非flagship + self-contained): {len(strong)}")
for r, n in byrepo.most_common(): print(f"  {r}: {n} 候选")
