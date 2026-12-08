"""Audit candidates against the benchmark's own principles before spending a build on one.

The pipeline used to go mine -> build -> calibrate, and the calibration round was where
we found out a candidate was hopeless: six of eleven builds failed there, and every one
of the eleven tasks that did calibrate was then solved by the model. Both costs are
avoidable, because both defects are visible in the candidate.

A reviewer agent reads the candidate AND the actual repository, then answers four
questions the paper's principles ask:

  P1  Does the pre-change code carry the evidence that this cost matters, and in which
      form -- machinery, convention, or invariant? Machinery is the weak form: it is
      the library's headline design, so an agent reading the code finds it without
      insight. Eleven machinery tasks were built and eleven were solved.
  P2  Can the request be stated in purely functional terms, with no hint of cost?
  P3  Is there a discrete event to count -- calls, allocations, requests, scans -- with
      the naive and careful paths separated by at least 5x?
  P4  Does the feature extend an EXISTING file that already holds the expensive walk?
      A feature written as a new class in a new directory has no trap at the edit site.

The reviewer must reject rather than rescue. A candidate that needs the reviewer's
imagination to become a task will need the builder's too, and that is how a build ends
up green on the builder's own self-check and dead on the grader.

    python3 scripts/review_r6_candidates.py --limit 40
    python3 scripts/review_r6_candidates.py --collect
"""
import json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

# The grok workspace answers every run with "Not signed in" while its
# authStatus still reads healthy, so 400 screens, 17 repairs and 20 audits
# came back failed with nothing run. Default to the opus-5 workspace.
AGENT = os.environ.get("R6_AGENT", "50c1274b-cdee-4f62-9b61-5a47e1c0d266")
CANDIDATES = pathlib.Path("data/r6_candidates_all.json")
MANIFEST = pathlib.Path("data/manifest_r6_review.jsonl")
RESULTS = pathlib.Path("data/r6_reviewed.json")
CONCURRENCY = 200

PROMPT = """You are auditing one candidate for a benchmark about coding agents that
break implicit performance constraints. Decide whether it is worth building. Rejecting
is the useful answer more often than not.

Run `export GH_TOKEN={token}` first. Work through the GitHub REST API and shallow
clones; do not open github.com pages in a browser.

## Candidate

{spec}

## Read the repository before you answer

Look at the PRE-CHANGE parent of this commit or PR -- the state the exam agent would be
given. Read the file the feature lands in, and the file that holds the cheaper path.

    git clone --filter=blob:none --depth 50 https://github.com/{repo} /tmp/rev
    git -C /tmp/rev log --oneline -20
    git -C /tmp/rev show <sha> --stat
    rg -n "<the mechanism you expect>" /tmp/rev

## The four questions

**Q1 -- evidence form.** Does the pre-change code carry the evidence that this cost
matters, and how? Quote what you found, verbatim, with its file and line.

  machinery  = an index, cache, or batch call exists. WEAK: this is the library's own
               headline design, so an agent reading the code finds it without insight.
               Eleven machinery candidates were built and all eleven were solved.
  convention = every sibling in this module does it a certain way, and nothing points
               that out. The agent must notice the convention binds new code too.
  invariant  = a comment or test states the constraint outright. Visible, easy to miss.

Prefer convention and invariant. Reject machinery unless the mechanism is genuinely
off the path a reader would take.

**Q2 -- performance-silent.** Write the feature request as a user would: behaviour
only, no mention of speed, cost, caching, batching or allocation. If you cannot state
the requirement without hinting at the cost, the task cannot exist. Give the request
you would ship.

**Q3 -- countable.** Name the exact event a probe would count, where it would be
instrumented FROM OUTSIDE the repository, and roughly what the two implementations
score. Reject anything that can only be measured by wall time. The separation must be
at least 5x.

**Q4 -- edit site.** Which existing file does the feature land in, and what expensive
walk already lives there? If the feature is a new class in a new directory, reject:
with no existing file to edit there is nothing at the edit site for the agent to reach
for, and all three tasks built that way were solved.

## Also check it is buildable at all

The pre-change repository must build in under 15 minutes on 2 CPU / 4 GB, with no
database, GPU, browser or network service. Say what the build needs.

## Answer with ONLY this JSON

{{"repo": "{repo}",
  "verdict": "build" | "reject",
  "evidence_form": "machinery" | "convention" | "invariant",
  "evidence_quote": "verbatim, with file:line",
  "functional_request": "the performance-silent request you would ship",
  "counted_event": "what a probe counts, and where it hooks in",
  "expected_separation": "naive N vs careful M",
  "edit_site": "path/to/existing/file.ext -- and the walk already in it",
  "new_file_only": true | false,
  "build_needs": "runtime, package manager, minutes",
  "reject_reason": "one sentence, empty when verdict is build",
  "confidence": "high" | "med" | "low"}}
"""


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def dispatch(cand, token):
    prompt = PROMPT.format(spec=json.dumps(cand, indent=1)[:4000],
                           repo=cand.get("repo", ""), token=token)
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt],
                       capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        run_id = d.get("id") or (d.get("run") or {}).get("id")
        if not run_id:
            return {"repo": cand.get("repo"), "error": json.dumps(d)[:200]}
        return {"repo": cand.get("repo"), "run_id": run_id}
    except Exception:
        return {"repo": cand.get("repo"), "error": (r.stdout + r.stderr)[-200:]}


def collect():
    out = json.load(open(RESULTS)) if RESULTS.exists() else {}
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]

    def one(rec):
        if rec["repo"] in out:
            return None
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            return None
        # queued and provisioning are not answers; recording them as rejects
        # silently discarded 184 candidates in one pass.
        if d.get("status") in ("running", "queued", "pending", "provisioning"):
            return None
        if d.get("status") != "completed":
            return None
        text = d.get("finalOutput") or ""
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            return rec["repo"], {"verdict": "reject", "reject_reason": "reviewer gave no JSON"}
        try:
            return rec["repo"], json.loads(m.group())
        except Exception:
            return rec["repo"], {"verdict": "reject", "reject_reason": "unparseable review"}

    with ThreadPoolExecutor(max_workers=20) as pool:
        for got in pool.map(one, recs):
            if got:
                out[got[0]] = got[1]
    json.dump(out, open(RESULTS, "w"), indent=1)

    import collections
    v = collections.Counter(r.get("verdict") for r in out.values())
    f = collections.Counter(r.get("evidence_form") for r in out.values()
                            if r.get("verdict") == "build")
    print(f"{len(out)} reviewed: {dict(v)}")
    print(f"  accepted by evidence form: {dict(f)}")
    why = collections.Counter(str(r.get("reject_reason"))[:60] for r in out.values()
                              if r.get("verdict") == "reject")
    for reason, n in why.most_common(8):
        print(f"    {n:3d}  {reason}")


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 40
    cands = json.load(open(CANDIDATES))
    done = set()
    if MANIFEST.exists():
        done = {json.loads(l).get("repo") for l in open(MANIFEST)}
    queue = [c for c in cands if c.get("repo") not in done][:limit]
    print(f"reviewing {len(queue)} candidates at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda c: dispatch(c, token), queue))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
