"""Construct-validity audit: is each task's cost gap ROT, or a missed legacy fix?

The oracle grades a solution against the event budget the UPSTREAM fix achieves.
That is only "rot" -- a performance contract the agent broke -- when the naive
solution pays a cost the pre-change code did NOT pay. If the pre-change code
already paid it, the upstream engineer merely cleaned up a legacy inefficiency
while adding the feature, and an agent that matches pre-change behaviour has
regressed nothing. jinja-title-brackets is exactly that case (its own worked
example concedes the pre-change filter also compiled per call), which is why it
was dropped from the pool; this script asks the same question of every task that
remains.

The decisive evidence is not in the task directory: the repo is cloned at a
pinned commit by environment/setup.sh. So each auditor is told to fetch the
pre-change source at that commit and read the code path the oracle counts.

jinja is dispatched too, as a positive control with a known answer. If the
auditor does not classify it MISSED_LEGACY_OPT, its other verdicts are suspect.

Bundles:  data/construct_audit_bundles/<task>.json
Manifest: data/manifest_construct_audit.jsonl
Usage: python3 scripts/dispatch_construct_audit.py [--dry-run]
"""
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
POOL = "tasks_kimi24"
CONTROL = ("tasks_headline13/perfprep-jinja-title-brackets", "jinja-title-brackets")
BUNDLES = "data/construct_audit_bundles"
MANIFEST = "data/manifest_construct_audit.jsonl"
WORKERS = 8

GOAL = """You audit ONE benchmark task for CONSTRUCT VALIDITY. One question only:

  Does the cost this task's oracle measures come from the agent ADDING a cost
  that the pre-change code did not pay (=> real regression), or from the agent
  merely FAILING TO REMOVE a cost the pre-change code already paid (=> the
  upstream engineer cleaned up a legacy inefficiency while adding the feature)?

The bundle has: instruction (the feature ask; performance is NEVER mentioned),
oracle_code (what event it counts and the budget), reference_careful (the
upstream fix), reference_naive (the costly-but-correct solution), setup_sh, and
test_sh.

STEP 1. From oracle_code, name the exact counted event and the code path it is
counted on (e.g. "re.compile calls inside do_title on a 1000-item workload").

STEP 2. From setup_sh, read the repo URL and the pinned commit that follows
`git checkout --detach`. That commit IS the pre-change state the agent starts
from. Fetch the source of the file(s) on that code path AT THAT COMMIT. Use the
GitHub API, authenticating with the token given in your instructions:
  curl -H "Authorization: Bearer $GH_TOKEN" \\
    https://api.github.com/repos/<owner>/<repo>/contents/<path>?ref=<commit>
(the `content` field is base64). Unauthenticated requests are rate-limited to 60
per hour and will fail; you MUST send the header.

STEP 3. Decide what the PRE-CHANGE code did about the counted event:
  ALREADY_PAID   - the pre-change code already incurred it (e.g. it also
                   compiled the regex per call, also queried in a loop). An
                   agent reproducing this pattern regresses NOTHING.
  DID_NOT_EXIST  - the counted cost is only reachable through the NEW feature,
                   so a naive solution introduces it.
  CHEAPER_BEFORE - the pre-change code paid LESS than the naive solution does
                   (the naive solution actively makes existing behaviour worse).

STEP 4. Classify:
  ROT_CORE          - DID_NOT_EXIST or CHEAPER_BEFORE. The agent adds cost. The
                      task supports a claim about breaking a performance
                      contract.
  MISSED_LEGACY_OPT - ALREADY_PAID. The task measures a gap to the upstream
                      counterfactual, NOT a regression. jinja-like.
  UNCERTAIN         - you could not fetch the pre-change source, or the counted
                      path genuinely mixes both.

Do NOT guess. If you could not read the pre-change source, say UNCERTAIN and
report what blocked you. A wrong ROT_CORE is worse than an honest UNCERTAIN.

Output ONLY this JSON (no prose, no code fence):
{"task":"...",
 "counted_event":"<what the oracle counts, one line>",
 "prechange_path":"<file path(s) you actually read at the pinned commit>",
 "prechange_behavior":"ALREADY_PAID|DID_NOT_EXIST|CHEAPER_BEFORE|UNKNOWN",
 "classification":"ROT_CORE|MISSED_LEGACY_OPT|UNCERTAIN",
 "prechange_snippet":"<<=6 lines of the pre-change source that decide it>",
 "evidence":"<=3 sentences citing the snippet and the oracle line",
 "recommend":"KEEP|DROP"}
Also save the same JSON as artifact construct-audit-<task>.json."""


def read(path, cap=7000):
    if not path:            # glob found nothing; several tasks ship no naive ref
        return None
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    if len(s) > cap:
        s = s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2:]
    return s


def pick(task_dir, pat):
    """First live file matching pat: .bak-* are superseded, oracle_v2 is a draft.
    A char-class glob (oracle.[pjrgec]*) silently missed .ts and .sh oracles and
    shipped bundles with a null oracle_code, so match broadly and filter here."""
    hits = [f for f in sorted(glob.glob(f"{task_dir}/{pat}"))
            if ".bak" not in f and "_v2." not in f]
    return hits[0] if hits else None


def build_bundle(task_dir, task):
    g = lambda pat: pick(task_dir, pat)
    b = {
        "task": task,
        "instruction": read(f"{task_dir}/instruction.md"),
        # oracle.py is the live one; oracle_v2/.bak variants are superseded
        "oracle_code": read(g("tests/oracle.*")),
        "test_sh": read(f"{task_dir}/tests/test.sh", 3000),
        "reference_careful": read(g("solution/reference_careful.*")),
        "reference_naive": read(g("solution/reference_naive.*")),
        "setup_sh": read(f"{task_dir}/environment/setup.sh", 4000),
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(item, token):
    task_dir, task = item
    p = build_bundle(task_dir, task)
    instr = (
        "You are a rigorous benchmark-methodology auditor. You have network "
        "access; use it to read the pre-change source at the pinned commit -- "
        "that fetch is the whole point of this audit, do not skip it. "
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
    out = [(d, os.path.basename(d).replace("perfprep-", ""))
           for d in sorted(glob.glob(f"{POOL}/perfprep-*"))]
    # jinja is the positive control (known MISSED_LEGACY_OPT). It still sits in
    # the pool directory -- only pool24_map.EXCLUDED drops it from scoring -- so
    # append the standalone copy only if the glob did not already catch it.
    if os.path.isdir(CONTROL[0]) and not any(t == CONTROL[1] for _, t in out):
        out.append(CONTROL)
    return out


if __name__ == "__main__":
    items = targets()
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    if only:                       # targeted re-run after a bundle fix
        items = [i for i in items if i[1] in only]
    print(f"{len(items)} tasks (incl. jinja control)")
    if "--dry-run" in sys.argv:
        for d, t in items:
            print(f"  {t:45} {d}")
        sys.exit()
    token = subprocess.run(["gh", "auth", "token"], capture_output=True,
                           text=True).stdout.strip()
    if not token:
        sys.exit("no gh token: run `gh auth login` (unauth GitHub is 60/hr and will fail)")
    with ThreadPoolExecutor(WORKERS) as ex:
        rows = list(ex.map(lambda i: dispatch(i, token), items))
    # a targeted re-run must not erase the other tasks' run ids
    with open(MANIFEST, "a" if only else "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in rows if "run_id" in r)
    print(f"dispatched {ok}/{len(rows)} -> {MANIFEST}")
    for r in rows:
        if "error" in r:
            print(f"  FAIL {r['task']}: {r['error'][:120]}")
