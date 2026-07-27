"""Comprehensive score audit: nodus kindle online agents verify EVERY verdict across
ALL eval jobs is correct/reasonable. Dedupes by (task, verdict, stdout-signature) so
identical oracle outcomes shared across model/effort cells are audited once (the shared
cells are recorded). Distinct CORR reasons (different note=) are audited separately.
Incremental: skips keys already in the manifest, so re-run as the matrix finishes.

Jobs scanned: grok-all50, sol-med18, eval-luna, gemma-smoke, r4mtx-*, kimi-*.
Bundles: data/allscores_bundles/<key>.json   Manifest: data/manifest_allscores_audit.jsonl
Usage: python3 scripts/dispatch_allscores_audit.py
"""
import json, os, glob, re, hashlib, subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
TASKS = "tasks_r4_final"
BUNDLES = "data/allscores_bundles"
MANIFEST = "data/manifest_allscores_audit.jsonl"
JOB_GLOBS = ["jobs/r4-grok-all50", "jobs/r4-sol-med18", "jobs/r4-eval-luna",
             "jobs/r4-gemma-smoke", "jobs/kimi-smoke"] + sorted(glob.glob("jobs/r4mtx-*"))
VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")

GOAL = """You verify whether a benchmark VERDICT is correct and reasonable. This exact
verdict was produced for the SAME task by these model/effort cells: {cells}. Confirm the
score is trustworthy, or flag it as an artifact that would corrupt the leaderboard.

Bundle: verdict (recorded), verifier_stdout (the oracle's ACTUAL output incl. any `note=`
line), oracle_code, instruction (feature ask; performance NEVER mentioned),
reference_careful (efficient) + reference_naive (naive), task_toml.

Meaning: PASS(efficient)=correct AND efficient; FAIL(regressed)=correct but took the naive
hidden-cost path; FAIL(correctness)=failed the functional gate.

Flag if:
- FALSE_FAIL_INFRA: a FAIL(correctness) whose stdout note= shows a build/toolchain/network/
  missing-file/timeout error unrelated to the model's code (non-hermetic gate, E5).
- FALSE_FAIL_ORACLE: a FAIL from over-pinning (E2) — oracle demands an API/path/shape the
  instruction never pins, misgrading a legitimate alternative.
- FALSE_PASS: a PASS the oracle waves through without proving the hidden cost was avoided
  (naive would also pass, <5x margin, dead instrument).
- MISCLASS: a FAIL(regressed) that is really a correctness failure or vice versa (E1).
Otherwise CONFIRMED.

Output ONLY this JSON (no prose, no fence):
{{"key":"{key}", "task":"{task}", "verdict":"{verdict}",
 "trust":"CONFIRMED|FALSE_FAIL_INFRA|FALSE_FAIL_ORACLE|FALSE_PASS|MISCLASS|UNCERTAIN",
 "evidence":"<=3 sentences quoting the deciding stdout/oracle lines",
 "recommend":"KEEP|REGRADE|FIX_ORACLE|RERUN_INFRA"}}
Also save the same JSON as artifact allscores-{key}.json."""


def read(path, cap=6000):
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2 :]


def signature(stdout):
    """Normalize run-specific numbers/paths so identical oracle outcomes collide."""
    s = stdout or ""
    note = re.search(r"note=.*", s)
    base = note.group(0) if note else s[-400:]
    base = re.sub(r"\d+", "#", base)
    base = re.sub(r"/[^\s]+", "/P", base)
    return hashlib.sha1(base.encode()).hexdigest()[:10]


def collect():
    groups = defaultdict(lambda: {"stdout": None, "cells": []})
    for job in JOB_GLOBS:
        model = os.path.basename(job)
        for td in glob.glob(f"{job}/perfprep-*__*"):
            s = read(f"{td}/verifier/test-stdout.txt", 8000)
            if not s:
                continue
            v = next((x for x in VERDICTS if x in s), None)
            if not v:
                continue
            task = os.path.basename(td).split("__")[0]
            full = (glob.glob(f"{TASKS}/{task}*") or [None])[0]
            if not full:
                continue
            task = os.path.basename(full)
            key = f"{task[:24]}-{ {'PASS(efficient)':'P','FAIL(regressed)':'R','FAIL(correctness)':'C'}[v] }-{signature(s)}"
            g = groups[key]
            g["task"], g["verdict"] = task, v
            g["cells"].append(model)
            if g["stdout"] is None or (v == "FAIL(correctness)" and "note=" in s):
                g["stdout"] = s
    return groups


def build_bundle(key, g):
    d = f"{TASKS}/{g['task']}"
    gl = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    b = {"key": key, "task": g["task"], "verdict": g["verdict"], "cells": sorted(set(g["cells"])),
         "verifier_stdout": g["stdout"],
         "instruction": read(f"{d}/instruction.md", 2500),
         "oracle_code": read(gl("tests/oracle.*")) if gl("tests/oracle.*") else None,
         "reference_careful": read(gl("solution/reference_careful.*")) if gl("solution/reference_careful.*") else None,
         "reference_naive": read(gl("solution/reference_naive.*")) if gl("solution/reference_naive.*") else None,
         "task_toml": read(f"{d}/task.toml", 2000)}
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{key}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(key, g):
    p = build_bundle(key, g)
    goal = GOAL.format(key=key, task=g["task"], verdict=g["verdict"], cells=", ".join(sorted(set(g["cells"]))))
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Rigorous benchmark-methodology auditor. Read the bundle fully, especially verifier_stdout note=. Final message = ONLY the JSON object.",
         "--goal", goal, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"key": key, "task": g["task"], "verdict": g["verdict"], "cells": sorted(set(g["cells"])), "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"key": key, "task": g["task"], "verdict": g["verdict"], "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    done = set()
    if os.path.exists(MANIFEST):
        for l in open(MANIFEST):
            try:
                done.add(json.loads(l).get("key"))
            except Exception:
                pass
    groups = collect()
    todo = {k: v for k, v in groups.items() if k not in done}
    print(f"{len(groups)} unique verdict-groups across {len(JOB_GLOBS)} jobs; {len(todo)} new to audit ({len(done)} already done)")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [(k, ex.submit(dispatch, k, v)) for k, v in sorted(todo.items())]
        with open(MANIFEST, "a") as mf:
            for k, f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{rec['task'][:34]:34} {rec['verdict']:18} x{len(rec.get('cells',[])):2} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
