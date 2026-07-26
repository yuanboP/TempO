"""Round-3 breadth: fan out one nodus agent per lane (NEW agent, kindle-alpha-api ONLY — see AGENTS.md)
to HUNT NEW candidate libraries, EXCLUDING everything already mined in rounds 1-2.
Writes data/manifest_libhunt_round3.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_libhunt_round3.py
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "scripts")
import dispatch_libhunt as lh   # reuse LANES, CONTEXT, GOAL

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_libhunt_round3.jsonl"
EXCLUDE = json.load(open("/tmp/mined_libs.json"))
EXCLUDE_TXT = ", ".join(EXCLUDE)

EXTRA = ("\n\n## HARD EXCLUSION (round 3)\nWe have ALREADY mined these libraries in earlier rounds — "
         "do NOT return any of them or close variants; find genuinely DIFFERENT libraries in your lane:\n"
         f"{EXCLUDE_TXT}\n")

def dispatch(lane_key):
    goal = lh.GOAL.format(context=lh.CONTEXT, lane_key=lane_key, lane_desc=lh.LANES[lane_key]) + EXTRA
    instr = ("You are a precise research assistant. FIRST run: export GH_TOKEN=" + TOKEN +
             " for any light github.com verification. Your final message must be ONLY the JSON array — no prose, no fence.")
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr,"--goal",goal],
                       capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d = json.loads(r.stdout); rid = d.get("id") or d.get("run",{}).get("id")
    except Exception:
        return {"lane": lane_key, "error": (r.stdout+r.stderr)[-160:]}
    return {"lane": lane_key, "run_id": rid}

# resume-safe
done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("lane"))
        except Exception: pass
lanes=[l for l in lh.LANES if l not in done]
print(f"广度 round-3: {len(lanes)} lanes 派发 (排除 {len(EXCLUDE)} 已挖库)")
with ThreadPoolExecutor(max_workers=10) as ex:
    res=list(ex.map(dispatch, lanes))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r.get("run_id")]
print(f"dispatched {len(ok)}/{len(lanes)}  ->  {MANIFEST}")
for r in res:
    if not r.get("run_id"): print("  ERR", r["lane"], r.get("error"))
