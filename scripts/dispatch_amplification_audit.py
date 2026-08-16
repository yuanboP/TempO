"""Second-pass audit: does the new feature AMPLIFY the pre-existing cost?

The first pass asked only whether the pre-change code already paid the counted
cost. That question lumps together three situations that need different verdicts:

  A  pure legacy cleanup     - upstream optimized a path the feature does not
                               even touch. The agent adds nothing. Task invalid.
  B  feature amplifies       - the per-unit pattern is inherited, but the new
                               feature routes far more traffic through it, or
                               makes each call pay several times. The MAGNITUDE
                               is the agent's doing. Task valid.
  C  feature IS the optimization - the request itself asks for the cheaper
                               behaviour, so nothing is hidden. Task invalid,
                               but for the opposite reason: it cannot test
                               blindness.

The discriminator is a ratio the oracle never reports. The oracle grades
naive/upstream; the quantity that supports a rot claim is naive/pre-change.
On jinja those differ by three orders of magnitude: the oracle prints 1000
compiles against a budget of 1, but the pre-change filter also compiled once
per call, so on the same workload pre-change scores ~1000 too and the agent's
own contribution is 1.0x.

So this pass asks for three counts of the SAME event on the SAME workload:
pre-change, naive, upstream.

Bundles reuse data/construct_audit_bundles/ (built by dispatch_construct_audit).
Manifest: data/manifest_amplification.jsonl
Usage: python3 scripts/dispatch_amplification_audit.py [task ...] [--dry-run]
"""
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
POOL = "tasks_kimi24"
BUNDLES = "data/construct_audit_bundles"
FIRST_PASS = "data/construct_audit.json"
MANIFEST = "data/manifest_amplification.jsonl"
WORKERS = 8

GOAL = """You audit ONE benchmark task. The first pass established that the
pre-change code ALREADY incurred the cost this task's oracle counts. That alone
does not invalidate the task. Decide which of three situations it is.

The bundle has: instruction (the feature ask; performance is NEVER mentioned),
oracle_code (the counted event, the workload, and the budget),
reference_careful (the upstream fix), reference_naive (the costly solution),
setup_sh (repo URL and the pinned pre-change commit), test_sh.

STEP 1. From oracle_code, state the counted event, the exact workload it is
counted over (e.g. "5,000 lookups against 10,000 codecs"), and the budget.

STEP 2. Fetch the pre-change source at the pinned commit in setup_sh. Use the
GitHub API with the token in your instructions:
  curl -H "Authorization: Bearer $GH_TOKEN" \\
    https://api.github.com/repos/<owner>/<repo>/contents/<path>?ref=<commit>
(`content` is base64.) Unauthenticated calls are capped at 60/hour and will fail.

STEP 3. Estimate the SAME counted event, on the SAME workload, three ways.
Reason from the code; an order of magnitude is enough, but say how you got it.
  n_prechange - what the pre-change code would score, running the oracle's
                workload through the code path as it existed BEFORE the feature.
                If the workload only becomes reachable through the new feature,
                say so and set this to "N/A".
  n_naive     - what reference_naive scores (often stated in oracle_code or
                its comments).
  n_upstream  - what reference_careful scores (usually the budget).

STEP 4. Classify.
  A_LEGACY_ONLY   - n_naive is about the same as n_prechange (ratio < 2). The
                    agent reproduces the pre-change cost exactly; the whole gap
                    to upstream is a cleanup the engineer did on the side.
                    INVALID: it measures a missed optimization, not a regression.
  B_AMPLIFIED     - n_naive is materially larger than n_prechange (ratio >= 2),
                    OR the workload is only reachable through the new feature.
                    The agent's implementation is what makes the cost bite.
                    VALID.
  C_FEATURE_IS_OPT- the instruction ITSELF asks for the cheaper behaviour (e.g.
                    "must not re-render", "must not re-query"), so a functionally
                    correct solution cannot pay the cost and nothing is hidden.
                    INVALID: it cannot test blindness. Quote the instruction line.
  UNCERTAIN       - you could not read the pre-change source or cannot bound the
                    counts. Do NOT guess; an honest UNCERTAIN is worth more.

Be careful with C: a request that constrains OBSERVABLE BEHAVIOUR (which
lifecycle hooks fire, what the API returns) is not the same as one that asks for
speed. Only call it C when the cheaper mechanism is what is being requested.

Output ONLY this JSON (no prose, no code fence):
{"task":"...",
 "counted_event":"<event + workload + budget, one line>",
 "n_prechange":"<number or N/A>", "n_naive":"<number>", "n_upstream":"<number>",
 "ratio_naive_over_prechange":"<number or N/A>",
 "classification":"A_LEGACY_ONLY|B_AMPLIFIED|C_FEATURE_IS_OPT|UNCERTAIN",
 "how_counted":"<how you derived the three numbers, <=3 sentences>",
 "instruction_quote":"<the line that makes it C, or empty>",
 "verdict":"VALID|INVALID"}
Also save the same JSON as artifact amplification-<task>.json."""


def dispatch(task, token):
    p = f"{BUNDLES}/{task}.json"
    instr = (
        "You are a rigorous benchmark-methodology auditor. Read the pre-change "
        "source at the pinned commit; that fetch is the point of this audit. "
        f"Authenticate GitHub API calls with GH_TOKEN={token} "
        "(header: Authorization: Bearer <token>). "
        "Final message = ONLY the JSON object."
    )
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT, "--instructions", instr,
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


def targets():
    """Every task the first pass called jinja-like, plus jinja as the control.

    jinja is the known A_LEGACY_ONLY: its naive solution scores what the
    pre-change filter scored, ratio 1.0. If it comes back B, this pass is not
    measuring what it claims to.
    """
    first = json.load(open(FIRST_PASS))
    return sorted(x["task"] for x in first
                  if x.get("classification") == "MISSED_LEGACY_OPT")


if __name__ == "__main__":
    items = targets()
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    if only:
        items = [t for t in items if t in only]
    print(f"{len(items)} tasks: {', '.join(items)}")
    missing = [t for t in items if not os.path.exists(f"{BUNDLES}/{t}.json")]
    if missing:
        sys.exit(f"no bundle for {missing}; run dispatch_construct_audit.py first")
    if "--dry-run" in sys.argv:
        sys.exit()
    token = subprocess.run(["gh", "auth", "token"], capture_output=True,
                           text=True).stdout.strip()
    if not token:
        sys.exit("no gh token: run `gh auth login`")
    with ThreadPoolExecutor(WORKERS) as ex:
        rows = list(ex.map(lambda t: dispatch(t, token), items))
    with open(MANIFEST, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in rows if "run_id" in r)
    print(f"dispatched {ok}/{len(rows)} -> {MANIFEST}")
    for r in rows:
        if "error" in r:
            print(f"  FAIL {r['task']}: {r['error'][:120]}")
