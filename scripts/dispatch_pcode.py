"""How do the successes succeed? Coding every PASS(efficient) trajectory.

The F1-F4 coding says where cost is lost. It cannot say what distinguishes the
runs that keep it, and that is the question the ablation raises: if naming the
invariant fixes most of the gap, the agents that already satisfy it might be
reasoning their way there, stumbling on it while editing, or simply reusing the
surrounding idiom without ever considering cost. Those imply different fixes.

Categories are ordered by how much deliberation the trace shows, and the coder
is told to take the LOWEST one it can support, so "deliberate" is never the
default. P3 is the interesting one for the paper: satisfying an unstated
constraint without ever writing it down is not the same skill as recognising it.

Bundles are the ones scripts/dispatch_fcode.py already built where they exist.
Kimi-K3 is excluded for the same reason as there: our extractor cannot read its
harness log.

Manifest: data/manifest_pcode.jsonl
Usage: python3 scripts/dispatch_pcode.py [--pass a|b] [--only FILE] [--dry-run]
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "scripts")
from dispatch_fcode import build_bundle, BUNDLES, AGENT, WORKERS

MANIFEST = "data/manifest_pcode.jsonl"
# kimi-code's log is now readable: scripts/stage_prep.payload_text gained a
# branch for its OpenAI chat shape, so nothing is excluded any more.
UNCODEABLE = set()

GOAL = """You code ONE coding-agent trajectory. This agent produced a patch that was
functionally correct AND stayed inside a hidden cost budget: the repository
contained a cheaper mechanism, the request never mentioned performance, and this
agent's solution avoided the cost that most solutions incur.

The question is HOW the cost came to be avoided. Assign exactly one:

  P1 Deliberated before writing. Before the first file write, the trace states a
     cost, workload, scale or repeated-work concern, or names the cheap mechanism
     as the thing to reuse BECAUSE it is cheaper. The agent went looking.
  P2 Discovered while editing. No such statement before the first write, but
     during or after editing the trace shows the agent noticing the cost, and
     changing or checking its approach in response -- a revision, a second pass, a
     stated realisation.
  P3 Incidental. No record anywhere of cost, scale or efficiency reasoning. The
     agent reused the surrounding idiom, extended an existing helper, or made the
     minimal local edit, and that happened to be the cheap path. Correct by
     convention, not by consideration.
  P4 Verified after the fact. The agent wrote the patch, then explicitly checked
     its cost behaviour against some notion of a budget or workload before
     finishing, whether or not it changed anything.

Rules.
1. Cite record indices. A code with no index is not usable.
2. Take the LOWEST category you can support. P3 is the default; move up only on a
   quotable statement. Mentioning a cache or index while reading code is NOT P1
   unless the trace connects it to cost or to repeated work.
3. Generic quality talk ("clean", "idiomatic", "minimal", "follow the existing
   style") is P3, not P1. It is about form, not cost.
4. Do not infer from the outcome. The patch being efficient is given, and is not
   evidence that anyone thought about it.
5. P2 and P4 both need a visible event after the first write. If the only cost
   statement is in the closing summary and nothing was checked or changed, that is
   P3 with the summary noted.

The bundle has: instruction (the request; performance is never mentioned),
counted_event (what the oracle measures), efficient_mechanism (the upstream fix),
and records (the agent's own record stream, one per line, prefixed by index).

Output ONLY this JSON (no prose, no code fence):
{"trial":"...",
 "code":"P1|P2|P3|P4",
 "cost_named":true|false,
 "first_cost_record":<index or null>,
 "evidence_items":[<record indices>],
 "quote":"<<=200 chars, the words that decide it; empty for P3>",
 "rationale":"<=2 sentences"}
Also save the same JSON as artifact pcode-<trial>.json."""


def dispatch(row):
    trial = os.path.basename(row["trial_path"])
    p = f"{BUNDLES}/{trial}.json"
    if not os.path.exists(p):
        p, n = build_bundle(row)
        if not n:
            return {"trial": trial, "error": "no records"}
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a careful qualitative coder. Default to P3; "
                           "move up only on a quotable statement about cost. "
                           "Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"trial": trial, "task": row["task"], "model": row["model"],
                "tier": row["tier"], "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"trial": trial, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    rows = [r for r in json.load(open("data/canonical_cell_index.json"))
            if r["verdict"] == "PASS(efficient)" and r["model"] not in UNCODEABLE]
    if "--only" in sys.argv:
        want = set(json.load(open(sys.argv[sys.argv.index("--only") + 1])))
        rows = [r for r in rows if os.path.basename(r["trial_path"]) in want]
    print(f"{len(rows)} efficient trajectories -> {MANIFEST}")
    if "--dry-run" in sys.argv:
        sys.exit()
    with ThreadPoolExecutor(WORKERS) as ex:
        out = list(ex.map(dispatch, rows))
    mode = "a" if "--only" in sys.argv else "w"
    with open(MANIFEST, mode) as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(f"dispatched {sum(1 for r in out if 'run_id' in r)}/{len(out)}")
