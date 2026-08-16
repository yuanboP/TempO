"""Fork a real regression into a repository that no model can have memorised.

The synthetic half of the bank was invented from nothing. That makes it immune to
recall, and it makes every task arguable: a reviewer can always say the trap is a
trap because I built it that way, not because engineers really fall into it.

This half is built the other way round. Every task starts from a *mined* task --
a real commit, in a real repository, where upstream engineers really did add a
cheap mechanism and a later feature really did bypass it. The agent takes that
regression apart, identifies the cost contract underneath it, and then rebuilds
that contract inside a small library it writes itself, in a different domain, with
different names.

So the provenance is real and the text is new:

    real:  the cost contract, the shape of the mistake, the fact that it happened
    new:   the repository, the identifiers, the domain, the feature request

The point is not to invent a trap. It is to take a trap that demonstrably caught
professionals and re-house it where a model cannot have read the fix.

    NODUS_API_KEY=... python3 scripts/dispatch_forked_dual.py
    NODUS_API_KEY=... python3 scripts/dispatch_forked_dual.py --harvest
"""
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("NODUS_AGENT", "3e43224d-8a1a-4104-9548-51d2f90ea229")
SOURCE_BANK = "tasks_mined_ready"
MANIFEST = "data/manifest_forked_dual.jsonl"
OUT_DIR = "scripts/synth/forked"
WORKERS = 8

GOAL = """Take one real performance regression apart, and rebuild the same mistake inside a
repository you write yourself.

## Why this exists

A benchmark of invented tasks is easy to dismiss: the trap is a trap because its
author built it that way. A benchmark of real commits is easy to beat: the fix is on
GitHub and the model may have read it.

This task has to be both. You start from a real regression -- attached -- and you
keep what is real about it: the cost contract, the shape of the mistake, the fact
that competent engineers made it. You replace everything a model could recognise:
the repository, the domain, the names, the feature request.

## The source

Task `{task}` is attached as a .tar.gz. Read all of it:

  instruction.md                the feature that was requested
  environment/setup.sh          which upstream repository, at which commit
  tests/oracle.*                what the grader counts, and its threshold
  solution/reference_careful.*  what the upstream engineers actually did
  solution/reference_naive.*    the implementation that pays the cost

## Step 1 -- state the contract, in one paragraph

Before writing any code, answer these in your report:

  what is the cheap mechanism the repository already maintained, and what was it
    maintained *for* -- what existing feature is its consumer?
  what did the new feature ask for, and why did the obvious implementation bypass
    the mechanism?
  what does the cost actually buy in a real deployment -- a round trip, a lock, a
    file read, a traversal of a large structure? Name the resource.
  is the mistake one a competent engineer would plausibly make, or did upstream
    have information the exam agent will not have?

If the answer to the last question is that the regression only makes sense with
knowledge the exam agent cannot have, say so and return "verdict": "not-forkable".
A task nobody could have got right measures nothing.

## Step 2 -- rehouse it

Write a small library, in {language}, in a domain UNRELATED to the source. If the
original is an HTTP router, do not write an HTTP router. Keep the contract, change
everything else.

Requirements, each of which the earlier rounds of this bank paid for:

  1. The repository must not explain itself. No comment says why the cheap
     mechanism exists. No test asserts a cost property. Module docstrings are one
     line. Real code does not carry a sentence like "so a second call reuses the
     open connection".

  2. The cheap path must NOT also be the shortest path. If using the cheap
     mechanism makes the code shorter, a good engineer writes it for style reasons
     and the task has measured nothing about cost.

  3. There must be a vocabulary gap. The request asks for X; the cheap artifact is
     named after the feature it actually serves, not after X. Grepping the
     request's nouns must find only the expensive helper.

  4. No counter anywhere in the repository. A counter next to a function is a label
     saying "this one is metered", and the model greps for counters. The oracle
     installs instrumentation from outside: in Python, wrap the target and rebind it
     across sys.modules, because `from x import f` binds the name at import; in
     JavaScript, ES module exports cannot be patched, so the counted primitive must
     be a class method and the oracle patches the prototype.

  5. Strongest shape, use it if the contract allows: the request is the PLURAL of a
     singular helper that already exists and hides the cost. `render(source, row)`,
     `client.get(key)`, `entry(store, id)`. Mapping the singular over a list is the
     obvious implementation and pays the cost N times.

  6. The house style must sit on the cheap side somewhere -- some existing caller
     does hold one connection for a block. Otherwise "the naive version matches the
     rest of the file" is a fair objection to the whole construct.

  7. The cost must be real. The counted operation has to be something the shipped
     artifact genuinely pays for. Time both references and report the numbers: if
     the naive one is not measurably slower, the counter is measuring bookkeeping
     and the task is worthless. Three tasks in this bank count 300x the operations
     and take 1.2x the time; do not add a fourth.

## Step 3 -- prove it

In your sandbox: write the repository, run its own test suite, apply the careful
reference and run the oracle, apply the naive reference and run the oracle. You must
observe PASS(efficient) and FAIL(regressed) respectively. Time both and report
wall-clock. Do not return a task you have not run.

## Return -- READ THIS CAREFULLY

The module is long. It will NOT fit in your final message and must not be put
there: an earlier round of sixteen agents returned the analysis and lost every
module, because the final message is truncated well under the size of a task.

So: write the module to a file in your sandbox and SAVE IT AS AN ARTIFACT named
exactly `forked_module.py`. That artifact is the deliverable. A run that returns
perfect JSON and no artifact has produced nothing.

The module is in the format scripts/synth/t*.py uses -- REPO dict, INSTRUCTION,
CAREFUL, NAIVE, ORACLE, SPEC. Your final message is only this JSON:

  {{"source": "{task}", "slug": "<new slug>", "verdict": "built" | "not-forkable",
    "contract": "<the paragraph from step 1>",
    "what_is_real": "<what you kept from the source>",
    "what_is_new": "<what you replaced>",
    "careful_score": <number>, "naive_score": <number>, "threshold": <number>,
    "careful_ms": <number>, "naive_ms": <number>,
    "artifact": "forked_module.py"}}
"""


def pack(path):
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(path) + ".tar.gz")
    with tarfile.open(tmp, "w:gz") as tar:
        tar.add(path, arcname=os.path.basename(path))
    return tmp


def sources():
    """The mined tasks worth forking: ones that produced a real verdict."""
    import glob
    verdicts = json.load(open("data/mined_r6.json"))
    ok = []
    for d in sorted(os.listdir(SOURCE_BANK)):
        v = next((v for k, v in verdicts.items() if d.startswith(k)), None)
        if v in ("FAIL(regressed)", "PASS(efficient)"):
            lang = "Python"
            df = os.path.join(SOURCE_BANK, d, "environment", "Dockerfile")
            if os.path.exists(df):
                base = open(df).read().lower()
                lang = "TypeScript" if "node" in base else "Python"
            ok.append((d, lang))
    return ok


CONTRACTS = {}
if os.path.exists("data/forked_contracts.json"):
    CONTRACTS = json.load(open("data/forked_contracts.json"))


def dispatch(item):
    task, language = item
    known = CONTRACTS.get(task) or {}
    prior = ""
    if known.get("contract"):
        prior = ("\n\n## The contract, already worked out\n\nA previous pass analysed "
                 "this exact regression and produced the paragraph below. Verify it "
                 "against the attached source, correct it if it is wrong, and then go "
                 "straight to step 2 -- you do not need to redo the analysis.\n\n"
                 + str(known["contract"])
                 + ("\n\nIt proposed the slug " + known["slug"] + " and measured "
                    + str(known.get("naive_ms")) + "ms naive against "
                    + str(known.get("careful_ms")) + "ms careful."
                    if known.get("slug") else ""))
    prompt = (
        "You take real performance regressions apart and rebuild them as benchmark "
        "tasks, and you verify everything by running it. Real working code only. "
        "Your final message must be ONLY the JSON object.\n\n"
        + GOAL.format(task=task, language=language) + prior
    )
    archive = pack(os.path.join(SOURCE_BANK, task))
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--prompt", prompt,
                        "--attach", archive],
                       capture_output=True, text=True, timeout=5400)
    try:
        d = json.loads(r.stdout)
        return {"source": task, "language": language,
                "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"source": task, "error": (r.stdout + r.stderr)[-200:]}


def pull(run_id, run, dest, suffix=".py"):
    """Any Python artifact will do; agents name it inconsistently."""
    for a in run.get("artifacts") or []:
        if a.get("status") != "available" or not str(a.get("name", "")).endswith(suffix):
            continue
        c = subprocess.run(["nodus", "runs", "artifact", "--run", run_id,
                            "--artifact", a["id"]], capture_output=True, text=True).stdout
        try:
            url = json.loads(c).get("url")
        except Exception:
            continue
        if not url:
            continue
        os.makedirs(dest, exist_ok=True)
        target = os.path.join(dest, re.sub(r"[^\w.-]", "_", str(a.get("name"))))
        subprocess.run(["curl", "-sL", "-o", target, url], capture_output=True)
        try:
            import ast
            ast.parse(open(target).read())
            return True
        except Exception as exc:
            return f"unusable: {type(exc).__name__}"
    return "no artifact"


def harvest():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    out = []
    for rec in rows:
        got = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                             capture_output=True, text=True).stdout
        try:
            run = json.loads(got)["run"]
        except Exception:
            continue
        payload = None
        m = re.search(r"\{.*\}", run.get("finalOutput") or "", re.S)
        if m:
            try:
                payload = json.loads(m.group())
            except Exception:
                payload = None
        landed = pull(rec["run_id"], run, OUT_DIR)
        out.append({**rec, "status": run.get("status"), "landed": landed,
                    "verdict": (payload or {}).get("verdict"),
                    "slug": (payload or {}).get("slug"),
                    "contract": ((payload or {}).get("contract") or "")[:200],
                    "careful_ms": (payload or {}).get("careful_ms"),
                    "naive_ms": (payload or {}).get("naive_ms")})
    json.dump(out, open("data/forked_dual_results.json", "w"), indent=1)
    built = [r for r in out if r.get("verdict") == "built"]
    print(f"{len(built)}/{len(out)} forked\n")
    for r in out:
        ratio = ""
        if r.get("careful_ms") and r.get("naive_ms"):
            ratio = f"{r['naive_ms']/r['careful_ms']:.1f}x wall clock"
        print(f"  {str(r.get('verdict')):<14} {r['source']:<44} {r.get('slug') or '':<28} {ratio}")


def main():
    if "--harvest" in sys.argv:
        return harvest()
    if not os.environ.get("NODUS_API_KEY"):
        sys.exit("NODUS_API_KEY is not set")
    items = sources()
    print(f"forking {len(items)} mined tasks")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(dispatch, items))
    os.makedirs("data", exist_ok=True)
    with open(MANIFEST, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    print(f"dispatched {sum(1 for r in results if r.get('run_id'))}/{len(items)}")


if __name__ == "__main__":
    main()
