"""D2: per-task deep analysis of regressed trials by nodus kindle-alpha-api agents.
One run per clean19 task, attaching data/taskbundles/<task>.json.
Output per run: JSON with per-trial F1-F4 labels + evidence quotes + a LaTeX
appendix subsection. Manifest: data/manifest_taskdeep.jsonl.
Usage: python3 scripts/dispatch_taskdeep.py [task ...]   (default: all 19)
"""
import json, subprocess, sys, glob, os

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api

GOAL = """You are analyzing why coding agents produced functionally-correct but
performance-REGRESSED solutions on one benchmark task. The attached JSON bundle contains:
- instruction: the feature request the agents received (performance was never mentioned)
- reference_careful: the upstream engineers' efficient solution (reuses an existing mechanism)
- oracle: the deterministic checker that graded the trials
- trials: condensed trajectories of FAIL(regressed) trials. Each step has:
  "msg" (agent's visible message), "reasoning" (chain-of-thought, EMPTY for codex trials —
  codex encrypts thinking, only visible messages survive), "cmds" (shell commands), "obs"
  (truncated observation).
- verdict_counts: outcome per model|reasoning-tier for context.

# Step 1 — identify the mechanism
From reference_careful + oracle, state the existing efficient mechanism the engineers
reused: file, symbol names, and what makes it efficient.

# Step 2 — label every trial with the failure-mode taxonomy
F1 retrieval-failure: commands never searched/read the mechanism's symbols or region.
F2 connection-failure: agent READ the mechanism (grep/cat hit in cmds/obs) but its
   msg/reasoning never relates it to the task.
F3 judgment-failure: msg/reasoning shows awareness of the mechanism (or of a perf concern)
   but explicitly/implicitly dismisses reuse ("keep it simple", "a direct loop suffices").
F4 suppressed-signal: correct intention appears early ("should reuse X / follow the
   SetCache pattern") but the final implementation abandons it.
Rules: one primary label per trial + confidence (high/med/low). EVERY label must cite
verbatim evidence: for F1 cite the absence (list what WAS searched); for F2-F4 quote the
exact msg/reasoning text (<=40 words each) with step index. For codex trials (empty
"reasoning"), evidence tier is "visible-message only" — cap confidence at med and say so.
Do not invent quotes: copy substrings from the bundle only.

# Step 3 — task-level synthesis
Label distribution, dominant mode, 1-2 most striking quotes, and one sentence on what
this task reveals that others might not.

# Step 4 — LaTeX appendix subsection
Write a compact LaTeX block (aim <=0.5 column): \\subsection*{<task-name>} then:
(a) 2-3 sentences: feature asked, hidden mechanism, oracle signal; (b) outcome one-liner
from verdict_counts; (c) failure-mode analysis with 1-2 inline quotes (\\emph{} for quotes,
\\texttt{} for symbols; escape _ # % & properly). No \\begin{table}. Cross-model claims only
if supported by the trials you saw.

# Output — print ONLY this JSON object (no prose, no markdown fence):
{"task": "...",
 "mechanism": {"file": "...", "symbols": ["..."], "why_efficient": "..."},
 "trials": [{"trial": "<trial path from bundle>", "model": "...", "scaffold": "...",
             "label": "F1|F2|F3|F4", "confidence": "high|med|low",
             "mechanism_touched": true, "evidence": [{"step": 0, "quote": "..."}],
             "note": "<=1 sentence"}],
 "distribution": {"F1": 0, "F2": 0, "F3": 0, "F4": 0},
 "dominant_mode": "...", "striking_quotes": ["..."],
 "task_insight": "...",
 "latex": "..."}"""

def dispatch(task):
    bundle = f"data/taskbundles/{task}.json"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous research analyst. Read the attached JSON bundle fully, then complete the goal. Your final message must be ONLY the JSON object — no prose, no markdown fence. Also save the same JSON to an artifact file named taskdeep-" + task + ".json.",
         "--goal", GOAL, "--attach", bundle],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}
    return {"task": task, "run_id": run_id}

if __name__ == "__main__":
    tasks = sys.argv[1:] or sorted(
        os.path.basename(p)[:-5] for p in glob.glob("data/taskbundles/*.json"))
    with open("data/manifest_taskdeep.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:32} -> {rec.get('run_id', 'ERROR: ' + rec.get('error',''))}", flush=True)
