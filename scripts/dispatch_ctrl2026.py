"""Post-cutoff CONTROL-GROUP mining: for each of the clean15 tasks, one Nodus agent
hunts the SAME library for a SAME/SIMILAR performance optimization merged AFTER
2026-02-16 (GPT-5.6 knowledge cutoff) — structurally closed-book for every 5.6 variant.
Candidates become control tasks: pre-cutoff vs post-cutoff pass-rate gap quantifies
the memorization contribution.

Usage: NODUS_API_KEY=<new key> GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_ctrl2026.py
Appends data/manifest_ctrl2026.jsonl. Build stage reuses dispatch_buildtask GOAL later.
"""
import json, os, subprocess

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # default kindle-alpha-api (the only model this workspace may run)
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
MANIFEST = "data/manifest_ctrl2026.jsonl"
CUTOFF = "2026-02-16"

# task -> (spec file, unique substring of feature_pr identifying the original spec)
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

GOAL = """You are mining ONE open-source library's RECENT git history to find a CONTROL-GROUP
candidate for a coding-agent benchmark. We already built a task from this library's older history;
the hidden test was a performance optimization the engineers bundled into a user-facing change.
We now need a commit/PR from the SAME project merged STRICTLY AFTER {cutoff} (a model knowledge
cutoff) containing the SAME or a CLOSELY SIMILAR performance-optimization mechanism, so the task
is structurally closed-book (the fix cannot be in any model's training data).

## The original task (for mechanism reference)
- library: {library}   repo: {repo}
- original change: {feature_pr}
- user-facing ask was: {feature_prompt}
- hidden performance mechanism was: {hidden_prep}
- why the naive version was slow: {why_naive_slow}

## What to find
Scan MERGED PRs / commits of {repo} with merge/commit date > {cutoff}:
- a change a USER would ask for (feature/fix/behavior), where the engineer ALSO applied the same
  or a similar performance mechanism (same family: caching/premapping/single-pass/index-lookup/
  batching/avoiding forced work — judge similarity to the mechanism above), and a naive
  implementation would plausibly regress performance;
- SMALL and self-contained preferred (few files, < ~300 changed lines), parent state buildable;
- merge date STRICTLY after {cutoff} is a HARD requirement — verify the merged_at/committer date
  via the GitHub API and include it in output. Reject anything earlier.
- If {repo} is archived/inactive since {cutoff}, check the project's official successor repo
  (e.g. vuejs/vue -> vuejs/core) and say so in the output. If there is genuinely nothing, return
  the no_candidates object — do NOT pad with pre-cutoff or non-perf commits.

## Cost rules
- Use the GitHub REST API only: list PRs/commits, titles, bodies, files-changed with +/- counts.
  Do NOT fetch whole diffs (per-file patch of the 1-2 most relevant files is OK). Do NOT clone or build.

## Output — print ONLY a JSON array (no prose, no fence), 1-3 candidates, best first:
[{{
  "task_origin": "{task}",
  "library": "{library}",
  "repo": "the repo the candidate is in (may be successor repo)",
  "feature_pr": "PR #num or commit sha",
  "sha": "merge/feature commit sha",
  "before_sha": "parent sha (the 'before' state)",
  "merged_date": "ISO date, must be > {cutoff}",
  "feature_prompt": "the user-facing ask, phrased as a user would — NO hint of the perf mechanism",
  "hidden_prep": "the perf mechanism the engineers applied (the hidden test)",
  "mechanism_similarity": "how it mirrors the original task's mechanism (1-2 lines)",
  "naive_impl": "what a naive agent would write instead",
  "why_naive_slow": "why the naive version regresses (the measurable cost)",
  "perf_workload": "a concrete workload that exposes the gap (inputs + rough scale)",
  "expected_slowdown": "rough factor",
  "self_contained": "yes|partial|no + why",
  "buildability": "high|med|low + one line",
  "url": "github url"
}}]
or, if nothing qualifies: [{{"task_origin": "{task}", "library": "{library}", "no_candidates": true, "reason": "one line (e.g. repo frozen since 2021, successor also has no matching mechanism)"}}]
"""

INSTR = ("You are a precise software-archaeology assistant. Follow the cost rules strictly "
         "(no clone/build, no whole-repo diffs). The post-cutoff date requirement is hard — verify dates. "
         "Your final message must be ONLY the JSON array."
         " IMPORTANT: FIRST run: export GH_TOKEN=" + TOKEN +
         " ; then use `gh api <path>` or `curl -H \"Authorization: Bearer $GH_TOKEN\"` for EVERY "
         "github.com API call (authenticated = 5000/hr; unauth 60/hr will stall you).")

def load_spec(task):
    path, key = SPEC_KEY[task]
    for line in open(path):
        r = json.loads(line)
        if key in (r.get("feature_pr") or "") or key in (r.get("prep_ref") or ""):
            return r
    raise SystemExit(f"spec not found: {task} ({key} in {path})")

def dispatch(task):
    s = load_spec(task)
    goal = GOAL.format(task=task, cutoff=CUTOFF, library=s["library"], repo=s["repo"],
                       feature_pr=s.get("feature_pr", "?"),
                       feature_prompt=(s.get("feature_prompt") or "?")[:400],
                       hidden_prep=(s.get("hidden_prep") or "?")[:500],
                       why_naive_slow=(s.get("why_naive_slow") or "?")[:300])
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--instructions", INSTR, "--goal", goal],
                       capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout); rid = (d.get("run") or d).get("id")
    except Exception:
        return {"task": task, "library": s["library"], "error": (r.stdout + r.stderr)[-200:]}
    return {"task": task, "library": s["library"], "repo": s["repo"], "run_id": rid}

if __name__ == "__main__":
    done = set()
    if os.path.exists(MANIFEST):
        done = {json.loads(l)["task"] for l in open(MANIFEST) if "run_id" in l}
    with open(MANIFEST, "a") as mf:
        for task in SPEC_KEY:
            if task in done:
                print(f"{task:26} skip (already dispatched)"); continue
            out = dispatch(task)
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{task:26} -> {out.get('run_id') or 'ERROR: ' + out.get('error','')}", flush=True)
