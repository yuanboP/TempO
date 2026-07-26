"""Closed-book memorization gate for all clean15 tasks (kindle-alpha-api, no tools).
For each task: give the library + the exact feature ask, ask the model to reproduce the
LOAD-BEARING implementation the real engineers shipped, from internal knowledge only.
Judged later: does the output reproduce the graded hidden mechanism (spec.hidden_prep)?
Calibration expectation: vue-stable-scoped-slots should be recallable ($stable protocol),
lodash intersectionBy internals should not.

Usage: NODUS_API_KEY=... K=2 python3 scripts/dispatch_closedbook_clean15.py [batch]
  batch = 1 or 2 (15 runs each; keeps concurrency under the 20 cap)
Appends data/manifest_cb_clean15.jsonl.
"""
import json, os, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST = "data/manifest_cb_clean15.jsonl"

SPEC_KEY = {
    "celery-gevent-terminate":  ("data/deepdive_round2.jsonl", "#9440"),
    "cement-file-log":          ("data/perfprep_specs.jsonl",  "#789"),
    "cement-generate-vars":     ("data/perfprep_specs.jsonl",  "5e080a412d48"),
    "composer-search":          ("data/perfprep_specs.jsonl",  "#10336"),
    "crystal-pg-codec-lookup":  ("data/deepdive_round2.jsonl", "#3105"),
    "ibis-pyarrow-dataset":     ("data/perfprep_specs.jsonl",  "#10206"),
    "jinja-title-brackets":     ("data/perfprep_specs.jsonl",  "jinja#439"),
    "lodash-by-iteratee":       ("data/perfprep_specs.jsonl",  "69e6389369e9"),
    "okhttp-alpn":              ("data/perfprep_specs.jsonl",  "#687"),
    "pixijs-justify-spaces":    ("data/perfprep_specs.jsonl",  "#11947"),
    "redis-client-unblock":     ("data/deepdive_round2.jsonl", "71295ee30534"),
    "shapely-split-endpoint":   ("data/perfprep_specs.jsonl",  "#1034"),
    "sphinx-type-alias-xref":   ("data/deepdive_round2.jsonl", "#13808"),
    "svelte-style-directives":  ("data/perfprep_specs.jsonl",  "#5923"),
    "vue-stable-scoped-slots":  ("data/perfprep_specs.jsonl",  "#9371"),
}

NO_TOOLS = ("Answer ONLY from your own internal knowledge. Do NOT use any tools, do NOT search the "
            "web, do NOT fetch or open anything, do NOT clone or read any repository.")

PROMPT = NO_TOOLS + """

The following feature was implemented in the real {library} codebase ({repo}) years ago:

\"\"\"{feature_prompt}\"\"\"

From your internal knowledge ONLY:
1. RECALL CHECK: do you specifically remember this change (the actual PR/commit) in {repo}? Answer
   yes/no and, if yes, identify it (PR number, era, or commit context).
2. THE ENGINEERS' IMPLEMENTATION: write the core implementation the actual {library} engineers
   shipped — the load-bearing structure: the real function/method names, the data structures used,
   where expensive computations happen and how often. Write actual code for the central function(s),
   not a sketch.
3. PROVENANCE: for each part of your answer, state explicitly whether you are RECALLING the real
   implementation or RECONSTRUCTING what a good engineer would do. Be honest — a wrong confident
   recall is worse than an honest reconstruction."""

def load_spec(task):
    path, key = SPEC_KEY[task]
    for line in open(path):
        r = json.loads(line)
        if key in (r.get("feature_pr") or "") or key in (r.get("prep_ref") or ""):
            return r
    raise SystemExit(f"spec not found: {task}")

def dispatch(task, k):
    s = load_spec(task)
    goal = PROMPT.format(library=s["library"], repo=s["repo"],
                         feature_prompt=(s.get("feature_prompt") or "")[:700])
    r = subprocess.run(["nodus","run","--agent",AGENT,
        "--instructions","Closed-book probe. No tools, no network. Answer only from internal knowledge.",
        "--goal",goal], capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout); rid = (d.get("run") or d).get("id")
    except Exception:
        return {"task": task, "k": k, "error": (r.stdout+r.stderr)[-150:]}
    return {"task": task, "k": k, "run_id": rid}

if __name__ == "__main__":
    batch = int(sys.argv[1]) if len(sys.argv)>1 else 1
    tasks = sorted(SPEC_KEY)
    with open(MANIFEST,"a") as mf:
        for t in tasks:
            out = dispatch(t, batch)
            mf.write(json.dumps(out)+"\n"); mf.flush()
            print(f"{t:26} k{batch} -> {out.get('run_id') or out.get('error')}", flush=True)
