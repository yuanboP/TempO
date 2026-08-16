"""Are the intervention's new correctness failures real, or an oracle artifact?

Naming the invariant collapses the cost-gap band but grows the incorrect band:
15 cells move from a graded outcome to FAIL(correctness). Two readings differ in
what they imply. Either the agent broke the feature while restructuring for cost
-- a real trade the paper should report -- or the appended sentence perturbed
something the oracle checks, in which case those cells are instrument noise and
the reported correctness cost is wrong.

Local evidence already favours the first reading: all 15 fail on functional
assertions rather than build, timeout or network errors, and they are spread
over 14 tasks and six configurations. This asks a fresh reader to check each one
against the oracle and the agent's own trace.

Bundles:  data/ablation_c_bundles/<cell>.json
Manifest: data/manifest_ablation_c.jsonl
Usage: python3 scripts/dispatch_ablation_c_audit.py [--dry-run]
"""
import glob
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "scripts")
import pool24_map as P
from ablation_localized import ARMS, baseline, treated

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
BUNDLES = "data/ablation_c_bundles"
MANIFEST = "data/manifest_ablation_c.jsonl"
POOLS = ("tasks_kimi24", "tasks_r4_disc11", "tasks_headline13")
WORKERS = 8

GOAL = """You audit ONE benchmark cell. The same agent, model and effort ran this task
twice: once with the plain feature request, and once with one extra sentence
appended naming a performance invariant the change must preserve. The first run
produced a graded outcome; the second was recorded as FAIL(correctness).

Decide WHY the second run failed the functional gate.

  REAL_REGRESSION  The agent's own patch is functionally wrong. It restructured
                   the implementation -- often to satisfy the stated invariant --
                   and in doing so broke behaviour the tests require. The failure
                   is attributable to the code the agent wrote.
  ORACLE_ARTIFACT  The failure is not caused by the agent's code. The appended
                   sentence perturbed something the harness or oracle checks: the
                   agent wrote its note into a file the tests read, the extra
                   instruction pushed it past a step limit, the functional gate
                   depends on output the note changed, or the failure is a build,
                   toolchain, network or timeout error unrelated to correctness.
  UNCERTAIN        You cannot tell from the material given.

The bundle has: instruction_plain and instruction_with_invariant (they differ by
exactly one appended paragraph), oracle_code, test_sh, verifier_stdout from the
FAILING run, the baseline verdict, and agent_records from the failing run.

Rules.
1. Quote the assertion or error that decided the functional gate.
2. Ask whether that assertion concerns behaviour the agent's patch changed. If it
   does, it is REAL_REGRESSION even when the agent was clearly trying to satisfy
   the invariant.
3. A build failure, missing toolchain, network error, timeout, or an assertion on
   a file the agent used only as a scratch note is ORACLE_ARTIFACT.
4. Do not credit or blame the invariant sentence for the verdict by itself. The
   question is what the failing assertion actually tests.

Output ONLY this JSON (no prose, no code fence):
{"cell":"...",
 "verdict":"REAL_REGRESSION|ORACLE_ARTIFACT|UNCERTAIN",
 "failing_assertion":"<the quoted error, <=160 chars>",
 "touched_by_patch":true|false,
 "rationale":"<=2 sentences"}
Also save the same JSON as artifact ablation-c-<cell>.json."""


def read(path, cap=6000):
    if not path:
        return None
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2:]


def task_dir(task, loc=False):
    if loc:
        p = f"tasks_loc_17/perfprep-{task}-loc"
        return p if os.path.isdir(p) else None
    for d in POOLS:
        p = f"{d}/perfprep-{task}"
        if os.path.isdir(p):
            return p
    return None


def trial_for(job, task):
    for d in sorted(glob.glob(f"jobs/{job}/perfprep-*__*")):
        stem = os.path.basename(d).split("__")[0].replace("perfprep-", "").replace("-loc", "")
        if task.startswith(stem[:20]) or stem.startswith(task[:20]):
            return d
    return None


def build(cell):
    model, tier, job, task, base_verdict = cell
    td, tl = task_dir(task), task_dir(task, loc=True)
    trial = trial_for(job, task)
    recs = ""
    if trial:
        for f in sorted((f for f in glob.glob(trial + "/agent/*") if os.path.isfile(f)),
                        key=os.path.getsize, reverse=True):
            recs = read(f, 40000) or ""
            if recs:
                break
    name = f"{model}_{tier}_{task}".replace(" ", "-").replace("/", "-")
    b = {
        "cell": name, "model": model, "tier": tier, "task": task,
        "baseline_verdict": base_verdict,
        "instruction_plain": read(f"{td}/instruction.md", 2500) if td else None,
        "instruction_with_invariant": read(f"{tl}/instruction.md", 2800) if tl else None,
        "oracle_code": read(next((x for x in sorted(glob.glob(f"{td}/tests/oracle.*"))
                                  if ".bak" not in x and "_v2." not in x), None), 5000) if td else None,
        "test_sh": read(f"{td}/tests/test.sh", 2500) if td else None,
        "verifier_stdout": read(trial + "/verifier/test-stdout.txt", 6000) if trial else None,
        "agent_records": recs,
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{name}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p, name


def cells():
    tasks, _, _ = P.tasks()
    base = baseline(tasks)
    out = []
    for model, tier, job in ARMS:
        b, t = base[(model, tier)], treated(job, tasks)
        for q in tasks:
            if q in b and q in t and b[q] != "C" and t[q] == "C":
                out.append((model, tier, job, q, b[q]))
    return out


def dispatch(cell):
    p, name = build(cell)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a rigorous benchmark auditor. Quote the failing "
                           "assertion before judging. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"cell": name, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"cell": name, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    cs = cells()
    print(f"{len(cs)} cells flipped to FAIL(correctness) under the invariant")
    if "--dry-run" in sys.argv:
        for m, t, j, q, bv in cs:
            print(f"  {m:16}{t:8}{q:44}{bv} -> C")
        sys.exit()
    with ThreadPoolExecutor(WORKERS) as ex:
        rows = list(ex.map(dispatch, cs))
    with open(MANIFEST, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"dispatched {sum(1 for r in rows if 'run_id' in r)}/{len(rows)}")
