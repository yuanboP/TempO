"""Related-work sweep for the AAAI paper: 4 Nodus agents (kindle-alpha-api),
one per Related Work paragraph/lane. Each returns verified citations as JSON
(bibtex + relevance + differentiation). Writes data/manifest_relwork.jsonl.
Harvest with: nodus runs get --run <id>  (final message = JSON array).
"""
import json, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex harness + kindle-alpha-api

CONTEXT = """You are doing the related-work search for a paper being submitted to AAAI.

# The paper (so you can judge relevance and write differentiation notes)
Title: "Correct but Rotten: Measuring and Explaining Coding Agents' Blindness to
Implicit Performance Constraints". Contributions:
(1) RotCodeBench: a benchmark of ~19-29 tasks mined from REAL major-version
refactors in open-source libraries. Each task asks an agent to implement a
user-facing feature that upstream engineers implemented by REUSING an existing
efficient mechanism (cache / index / batch path). The agent gets only the
pre-change codebase + a functional requirement; performance is NEVER mentioned.
Grading is a deterministic black-box oracle (call counts, allocation counts,
request counts, wall time) -- no LLM judges. Ground truth = the engineers' own fix.
(2) Finding: frontier models implement the feature functionally CORRECTLY yet
regress performance in 50-86% of their correct solutions ("performance rot").
With an explicit one-sentence hint the same models pass far more often -> the
deficit is blindness to IMPLICIT constraints, not optimization skill.
(3) A trajectory-level failure-mechanism taxonomy (never retrieved the mechanism /
retrieved but never connected / connected but judged unnecessary / correct
intention voiced then dropped).
Framing: performance rot is the objectively measurable instance of a broader
class -- maintenance of implicit non-functional constraints during software
evolution."""

RULES = """
## Rules
- 4-8 papers/artifacts for your lane: the MOST citable and load-bearing, not exhaustive.
- VERIFY every item exists: fetch its arXiv abstract page / DOI / official page.
  Copy the title and author list from what you fetched, never from memory.
  If you cannot verify an item online, EXCLUDE it.
- Prefer: (a) canonical works reviewers expect, (b) 2025-2026 work we might be
  scooped by or must cite. Flag anything that looks like a direct competitor.
- Light network use: fetch abstract/landing pages only; do not download PDFs or clone repos.

## Output — print ONLY a JSON array (no prose, no markdown fence), one object per item:
[{
  "key": "bibtex citation key (authorYYshort)",
  "title": "...verified...",
  "authors": "First Author et al.",
  "venue_year": "e.g. ICLR 2024 / arXiv 2026",
  "url": "the URL you verified against",
  "bibtex": "complete bibtex entry, escaped as a JSON string",
  "relevance": "one sentence: why our paper must cite it",
  "differentiation": "one sentence: how our work differs (from the paper description above)",
  "competitor_risk": "none|low|high — does it threaten our novelty claim, and why in <=1 sentence"
}]"""

LANES = {
 "correctness-benchmarks": """Functional-correctness benchmarks for coding LLMs/agents.
Cover: SWE-bench and its variants (Verified/Live etc.), LiveCodeBench,
Terminal-Bench / Harbor, and the most-cited 2025-2026 agentic coding evals.
Angle for relevance notes: they all grade the explicit contract (does it work),
none observe the runtime cost of a correct solution.""",

 "perf-eval": """Performance-oriented evaluation of LLM-generated code.
Cover: benchmarks where the model is EXPLICITLY asked to optimize or write
efficient code (e.g. PIE / performance-improving edits, EffiBench, Mercury,
ECCO, and any 2025-2026 successors like SWE-Perf-style agentic perf benchmarks),
plus any work criticizing raw-speedup scoring reliability.
Angle: explicit optimization is the wrong probe for IMPLICIT constraint
maintenance -- our models solve explicit variants but rot on implicit ones.
This lane has the highest competitor risk: look hard for 2025-2026 work that
measures performance of agent code WITHOUT asking for performance.""",

 "static-quality": """Static code quality / structural decay, and its divergence from runtime behavior.
Cover: code smells / technical-debt / complexity metrics lines (canonical
citations), empirical studies on AI-generated code quality or code churn,
and SlopCodeBench (arXiv 2603.24755, Orlanski et al. -- VERIFY exact title,
authors, id): checkpointed feature accretion scored by structural erosion.
Angle: structural erosion is static and prospective (choose the right
architecture ahead of time); we measure a runtime, retrospective obligation
(notice and preserve existing efficient mechanisms). Structure and runtime
diverge.""",

 "agent-analysis": """Analysis of agent failures, trajectories, and implicit/unstated requirements.
Cover: failure taxonomies for LLM agents / coding agents from trajectories,
work on LLM-as-judge reliability (we need it to justify our deterministic-first
+ audited-judge protocol), instruction-following with implicit or unstated
constraints/requirements, and any work on models ignoring non-functional
requirements. 2025-2026 work prioritized.""",
}

def dispatch(lane_key, lane_desc):
    goal = f"{CONTEXT}\n\n# Your lane: **{lane_key}**\n{lane_desc}\n{RULES}"
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous academic research assistant with web access. Complete the goal. Your final message must be ONLY the JSON array — no prose, no markdown fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"lane": lane_key, "error": (r.stdout + r.stderr)[-200:]}
    return {"lane": lane_key, "run_id": run_id}

if __name__ == "__main__":
    only = sys.argv[1:] or list(LANES)
    with open("data/manifest_relwork.jsonl", "a") as mf:
        for lane in only:
            rec = dispatch(lane, LANES[lane])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{lane:24} -> {rec.get('run_id', 'ERROR: ' + rec.get('error',''))}", flush=True)
