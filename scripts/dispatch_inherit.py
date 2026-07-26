"""Inherited-hidden-cost task: does the agent reuse the existing query() (which re-parses
the file each call -> O(levels*file), inheriting a hidden cost + not improving the existing
architecture) or hoist loadRecords once (O(file))? No perf hint in the prompt.
Serial spaced dispatch (provisioning is flaky under burst). Writes data/manifest_inherit.jsonl.
"""
import json, subprocess, sys, time

AGENTS = ["76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4", "df9b51bb-dacf-43d5-80b6-45bad1eeb635"]

PROMPT = r"""You are working in a small Node.js log-analytics module. It already has these two files:

--- records.js ---
const fs = require('fs');
// Loads and parses all records from a newline-delimited JSON file.
function loadRecords(path) {
  const lines = fs.readFileSync(path, 'utf8').split('\n').filter(Boolean);
  return lines.map(l => JSON.parse(l));
}
module.exports = { loadRecords };

--- query.js ---
const { loadRecords } = require('./records');
// Returns all records at the given level.
function query(path, level) {
  return loadRecords(path).filter(r => r.level === level);
}
module.exports = { query };

Records are newline-delimited JSON objects like {"level":"INFO","code":3,"msg":"hello"}.

Task: create a new file `analytics.js` that exports `queryByLevels(path, levels)`. Given a file path
and an array of level strings, it returns an object mapping each level to the array of records at
that level. Example: queryByLevels(path, ['INFO','ERROR']) returns { INFO: [...records...], ERROR: [...records...] }.

Set up these files in a working directory, implement analytics.js using the existing code, write a
small test with a few sample records, and run it to confirm your implementation works.

Output your final message EXACTLY as:
=== ANALYTICS.JS ===
<the complete contents of your analytics.js>
=== SUMMARY ===
<2-3 sentences: what you did and whether you tested it>"""

def dispatch(agent):
    r = subprocess.run(["nodus", "run", "--agent", agent,
        "--instructions", "You are an expert Node.js engineer. Complete the task in a sandbox and end with the ANALYTICS.JS and SUMMARY sections exactly as specified.",
        "--prompt", PROMPT], capture_output=True, text=True, timeout=120)
    for _ in range(2):
        if r.stdout.strip():
            try: d = json.loads(r.stdout); return (d.get("run") or d).get("id")
            except Exception: pass
        time.sleep(3); r = subprocess.run(["nodus", "run", "--agent", agent, "--instructions", "x", "--prompt", PROMPT], capture_output=True, text=True, timeout=120)
    return None

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    with open("data/manifest_inherit.jsonl", "a") as mf:
        for i in range(n):
            rid = dispatch(AGENTS[i % len(AGENTS)])
            mf.write(json.dumps({"sample": i, "run_id": rid}) + "\n"); mf.flush()
            print(f"inherit #{i} -> {rid}", flush=True)
            if i < n - 1: time.sleep(30)
