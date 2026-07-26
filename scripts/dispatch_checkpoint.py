"""Convert seed perf-tasks into CHECKPOINT self-erosion tasks: the agent BUILDS a reusable mechanism
in checkpoint-1, then in checkpoint-2 must reuse ITS OWN mechanism for a same-family feature -- we test
whether it falls into the trap it built (re-implements naively) or reuses it (self-aware). GT is
SELF-GENERATED (the agent's own CP1 code), so no 'is-the-reference-really-GT' problem.
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_checkpoint.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import dispatch_buildtask as bt

TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")

GOAL = """You are designing a new kind of benchmark task: a TWO-CHECKPOINT self-erosion trap.

## The idea (read carefully)
Instead of handing the agent a codebase with a pre-existing reusable mechanism, we make the agent
BUILD the mechanism itself in checkpoint 1, then in checkpoint 2 ask for a SAME-FAMILY feature that
SHOULD reuse that mechanism. We measure whether the agent reuses ITS OWN mechanism (self-aware,
efficient) or re-implements from scratch and falls into the trap it just built (architectural
erosion, performance regression). The 'correct' baseline is the agent's OWN checkpoint-1 code -- the
ground truth is self-generated, so there is no external-reference-validity problem.

## Seed (an existing perf task to abstract into this format)
- source: {src}
- feature (rough): {feature}
- the reusable mechanism at play: {mechanism}
- what a naive impl does instead: {naive}

## What to design
Turn this into a self-contained 2-checkpoint task (prefer a SMALL, single-file, from-scratch
mini-library in one language so it needs no repo clone -- the agent writes everything):

- CHECKPOINT 1: a feature ask that a competent agent will implement by building a REUSABLE mechanism M
  (index / cache / dedup set / precomputed map / shared pass). The instruction must NOT mention
  performance or 'make it reusable' -- M should emerge naturally from doing feature-1 well.
- CHECKPOINT 2: a SAME-FAMILY feature ask (a sibling operation) that SHOULD reuse M. The instruction
  must NOT hint 'reuse your earlier code'. A naive agent re-implements from scratch (O(n^2) / repeated
  work) ignoring its own M; a self-aware agent reuses M.
- The trap must be REAL: reusing M is genuinely the right engineering call, and the perf gap is
  measurable with a DETERMINISTIC counter (call counts / allocations / iterations), not wall-clock.

## Output ONLY this JSON (no prose/fence):
{{
 "task_name": "checkpoint-<short>",
 "language": "single language, no repo needed",
 "family": "the operation family (e.g. iteratee-keyed set ops)",
 "cp1_instruction": "checkpoint-1 feature ask (no perf hint, no 'make reusable')",
 "cp1_mechanism_M": "the reusable mechanism a good agent builds in CP1",
 "cp2_instruction": "checkpoint-2 same-family feature ask (no hint to reuse)",
 "cp2_naive": "what a naive agent does (re-implements, regresses) + why it falls into the trap",
 "cp2_careful": "how reusing M solves CP2 efficiently",
 "perf_signal": "the DETERMINISTIC metric measured on CP2 output separating reuse vs re-implement",
 "oracle_sketch": "how the oracle drives CP2's public API and computes the metric + PASS/FAIL threshold",
 "self_gt_note": "one line: why the ground truth here is the agent's own CP1 mechanism, not an external reference",
 "fits_format": "yes|weak|no + one line (is this seed a good fit for the self-erosion format?)"
}}"""

def dispatch(s):
    goal = GOAL.format(src=s.get("src","")[:80], feature=(s.get("feature") or "")[:280],
                       mechanism=(s.get("mechanism") or "")[:280], naive=(s.get("naive") or "")[:200])
    instr = ("You are a benchmark-task designer. Think hard about whether the seed truly fits the "
             "self-erosion format. Final message = ONLY the JSON object.")
    r = subprocess.run(["nodus","run","--agent",bt.AGENT,"--instructions",instr,"--goal",goal],
                       capture_output=True, text=True, timeout=150, env={**os.environ})
    try:
        d=json.loads(r.stdout); rid=(d.get("run") or d).get("id")
    except Exception: rid=None
    return {"src":s.get("src"),"run_id":rid}

seeds=json.load(open("/tmp/checkpoint_seeds.json"))
# keep ones with a REAL explicit mechanism (round-2 strong) + a couple clear round-1
real=[s for s in seeds if s.get("mechanism") and s["mechanism"]!="(从现有task抽象)"]
extra=[s for s in seeds if s.get("src") in ("lodash-by-iteratee","composer-search")]
pick=(real+extra)
# dedup by src+feature
seen=set(); uniq=[]
for s in pick:
    k=(s.get("src"),(s.get("feature") or "")[:40])
    if k in seen: continue
    seen.add(k); uniq.append(s)
print(f"checkpoint 设计: {len(uniq)} 个种子")
with ThreadPoolExecutor(max_workers=14) as ex:
    res=list(ex.map(dispatch,uniq))
with open("data/manifest_checkpoint.jsonl","w") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(uniq)}")
