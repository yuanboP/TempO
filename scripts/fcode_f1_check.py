"""Mechanical F1 audit: did the trajectory ever touch the cheap mechanism?

The LLM coder returned F1 (never retrieved the evidence) on none of the coded
trajectories. F1 is a claim of absence, and the coding prompt tells the coder to
verify absence before asserting it, which biases against F1 exactly where the
paper's headline "the evidence was in context" lives. So the claim is checked
without the coder: take the symbols the efficient reference touches, and grep the
agent's own record stream for them.

An agent counts as having retrieved the evidence when its records mention the
mechanism's file, or at least two of its distinctive identifiers. This is a
generous test in the direction that HURTS the paper's claim -- a trajectory only
scores as retrieval-failure when nothing matches at all.

Usage: python3 scripts/fcode_f1_check.py
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, "scripts")
from stage_prep import records

POOL_DIRS = ("tasks_kimi24", "tasks_r4_disc11", "tasks_headline13")
STOP = set("""the and for not with this that from into your you are was were will
have has had can may use used using file files code test tests function return
new old set get add if else def class import export const let var true false
null none self this data value values name names type types path paths error""".split())


def task_dir(task):
    for d in POOL_DIRS:
        p = f"{d}/perfprep-{task}"
        if os.path.isdir(p):
            return p
    return None


def mechanism_tokens(td):
    """Identifiers and paths the careful reference introduces or touches."""
    f = next((x for x in sorted(glob.glob(f"{td}/solution/reference_careful.*"))), None)
    if not f:
        return set(), set()
    src = open(f, errors="replace").read()
    # some references ship the fix as a base85/zlib patch blob; no identifier
    # survives that, so the test cannot run on them and must say so rather than
    # score every trajectory on the task as a retrieval failure
    if re.search(r"b85decode|b64decode|zlib\.decompress", src):
        return set(), set()
    paths = set(re.findall(r"[\w./-]+\.(?:py|ts|js|go|rb|cs|ex|exs|cpp|c|h|php|java|rs)", src))
    idents = {t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{5,}", src)
              if t.lower() not in STOP}
    return paths, idents


def stream(trial_path):
    logs = [f for f in glob.glob(trial_path + "/agent/*") if os.path.isfile(f)]
    for f in sorted(logs, key=os.path.getsize, reverse=True):
        try:
            recs = records(f)
        except Exception:
            continue
        if recs:
            return " ".join(str(r) for r in recs)
    return ""


def main():
    rows = [r for r in json.load(open("data/canonical_cell_index.json"))
            if r["verdict"] == "FAIL(regressed)"]
    hits = collections.Counter()
    misses = []
    for r in rows:
        td = task_dir(r["task"])
        if not td:
            continue
        paths, idents = mechanism_tokens(td)
        if not paths and not idents:
            hits["untestable-reference"] += 1
            continue
        s = stream(r["trial_path"])
        if not s:
            hits["no-records"] += 1
            continue
        by_path = any(os.path.basename(p) in s for p in paths)
        n_ident = sum(1 for t in idents if t in s)
        if by_path or n_ident >= 2:
            hits["retrieved"] += 1
        else:
            hits["never-retrieved"] += 1
            misses.append((r["model"], r["tier"], r["task"], n_ident))

    n = hits["retrieved"] + hits["never-retrieved"]
    print(f"cost-gap trajectories tested: {n}")
    print(f"  touched the mechanism's file or >=2 of its identifiers: "
          f"{hits['retrieved']} ({hits['retrieved']/n:.0%})")
    print(f"  no match at all (mechanical F1)                       : "
          f"{hits['never-retrieved']} ({hits['never-retrieved']/n:.0%})")
    for k in ("untestable-reference", "no-records"):
        if hits[k]:
            print(f"  excluded, {k}: {hits[k]}")
    for m, t, task, k in misses[:12]:
        print(f"    {m:18}{t:8}{task:44}idents={k}")


if __name__ == "__main__":
    main()
