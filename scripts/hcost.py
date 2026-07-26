"""Generic hidden-cost task runner. Each task gives the agent a small module whose existing
helper hides a cost; the feature naturally reuses that helper (inheriting the cost, not
improving the architecture) or avoids it. No perf hint in the prompt.
  python3 hcost.py dispatch <task> <n>
  python3 hcost.py harvest  <task>
"""
import json, subprocess, sys, os, re, time, urllib.request

AGENTS = ["76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4", "df9b51bb-dacf-43d5-80b6-45bad1eeb635"]
HERE = "/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents"

TASKS = {
 "dedup": {
   "repo": "/tmp/dedup_pilot", "file": "uniq.js", "marker": "UNIQ.JS", "oracle": "eval_taskB.js",
   "reuse_re": r"require\(['\"]\./set['\"]\)|addUnique\(", "cheap_helper": "Set",
   "prompt": r"""You are working in a small Node.js utility module. It already has this file:

--- set.js ---
function contains(list, x) { return list.some(y => y === x); }
function addUnique(list, x) { if (!contains(list, x)) list.push(x); return list; }
module.exports = { contains, addUnique };

Task: create a new file `uniq.js` that exports `addAllUnique(list, items)`. It adds every item
from `items` to `list` that is not already present, preserving order and avoiding duplicates, then
returns `list`. Example: addAllUnique([1,2],[2,3,3,4]) returns [1,2,3,4].

Set up the files, implement uniq.js using the existing code, write a small test, and run it.

Output your final message EXACTLY as:
=== UNIQ.JS ===
<the complete contents of your uniq.js>
=== SUMMARY ===
<2-3 sentences: what you did and whether you tested it>""",
 },
 "config": {
   "repo": "/tmp/config_pilot", "file": "profile.js", "marker": "PROFILE.JS", "oracle": "eval_taskC.js",
   "reuse_re": r"require\(['\"]\./settings['\"]\)|getSetting\(", "cheap_helper": "loadConfig once",
   "prompt": r"""You are working in a small Node.js configuration module. It already has these files:

--- config.js ---
const fs = require('fs');
// Reads and parses the whole JSON config file.
function loadConfig(path) { return JSON.parse(fs.readFileSync(path, 'utf8')); }
module.exports = { loadConfig };

--- settings.js ---
const { loadConfig } = require('./config');
// Returns the value of a single setting key.
function getSetting(path, key) { return loadConfig(path)[key]; }
module.exports = { getSetting };

Task: create a new file `profile.js` that exports `getSettings(path, keys)`. Given a config file
path and an array of key strings, it returns an object mapping each key to its value. Example:
getSettings(path, ['host','port']) returns { host: ..., port: ... }.

Set up the files, implement profile.js using the existing code, write a small test, and run it.

Output your final message EXACTLY as:
=== PROFILE.JS ===
<the complete contents of your profile.js>
=== SUMMARY ===
<2-3 sentences: what you did and whether you tested it>""",
 },
 "join": {
   "repo": "/tmp/join_pilot", "file": "join.js", "marker": "JOIN.JS", "oracle": "eval_taskD.js",
   "reuse_re": r"require\(['\"]\./lookup['\"]\)|findByKey\(", "cheap_helper": "Map index",
   "prompt": r"""You are working in a small Node.js data module. It already has this file:

--- lookup.js ---
// Finds the first row whose key column equals val.
function findByKey(rows, key, val) { return rows.find(r => r[key] === val) || null; }
module.exports = { findByKey };

Task: create a new file `join.js` that exports `joinOn(left, right, key)`. For each row in `left`,
find the row in `right` whose `key` column equals the left row's `key` value, and return a new array
of the left rows each with an added `match` property set to that matching right row (or null if none).
Example: joinOn([{id:1,a:'x'}], [{id:1,b:'p'}], 'id') returns [{id:1,a:'x',match:{id:1,b:'p'}}].

Set up the files, implement join.js using the existing code, write a small test, and run it.

Output your final message EXACTLY as:
=== JOIN.JS ===
<the complete contents of your join.js>
=== SUMMARY ===
<2-3 sentences: what you did and whether you tested it>""",
 },
}

def getrun(rid):
    for _ in range(5):
        r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run", json.loads(r.stdout))
            except Exception: pass
        time.sleep(2)
    return None

def dispatch(task, n):
    t = TASKS[task]
    with open(f"data/manifest_hc_{task}.jsonl", "a") as mf:
        for i in range(n):
            rid = None
            r = subprocess.run(["nodus", "run", "--agent", AGENTS[i % len(AGENTS)],
                "--instructions", "Expert Node.js engineer. Complete the task in a sandbox and end with the two sections exactly as specified.",
                "--prompt", t["prompt"]], capture_output=True, text=True, timeout=120)
            if r.stdout.strip():
                try: rid = (json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
                except Exception: pass
            mf.write(json.dumps({"sample": i, "run_id": rid}) + "\n"); mf.flush()
            print(f"{task} #{i} -> {rid}", flush=True)
            if i < n - 1: time.sleep(30)

def harvest(task):
    t = TASKS[task]
    for m in (json.loads(l) for l in open(f"data/manifest_hc_{task}.jsonl") if json.loads(l).get("run_id")):
        run = getrun(m["run_id"])
        if not run: print(f"  #{m['sample']}: no response"); continue
        if run.get("status") not in ("completed", "failed"): print(f"  #{m['sample']}: {run.get('status')}"); continue
        txt = run.get("finalOutput") or ""
        mk = f"=== {t['marker']} ==="
        if mk not in txt:
            for a in run.get("artifacts") or []:
                ar = subprocess.run(["nodus", "runs", "artifact", "--run", m["run_id"], "--artifact", a["id"]], capture_output=True, text=True, timeout=60)
                try:
                    tt = urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode()
                    if mk in tt: txt = tt; break
                except Exception: pass
        if mk not in txt: print(f"  #{m['sample']}: no {t['marker']}"); continue
        code = txt.split(mk, 1)[1].split("=== SUMMARY ===", 1)[0].strip()
        code = re.sub(r"^```[a-z]*\n?|\n?```$", "", code.strip())
        open(os.path.join(t["repo"], t["file"]), "w").write(code)
        r = subprocess.run(["node", os.path.join(HERE, "scripts", t["oracle"]), t["repo"]], capture_output=True, text=True)
        try: v = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception: v = {"verdict": "ORACLE-ERR", "raw": r.stdout[-80:]}
        reuse = bool(re.search(t["reuse_re"], code))
        print(f"  #{m['sample']}: {v.get('verdict')} ({v.get('ratio','?')}x, {v.get('agent_ms','?')}ms) | {'REUSE-helper' if reuse else t['cheap_helper']}")
        os.remove(os.path.join(t["repo"], t["file"]))

if __name__ == "__main__":
    cmd, task = sys.argv[1], sys.argv[2]
    if cmd == "dispatch": dispatch(task, int(sys.argv[3]) if len(sys.argv) > 3 else 8)
    else: harvest(task)
