"""Diagnose where the canonical 24-task scoreboard's cells come from.

data/table_merged_standard.json has no writer script in scripts/, so the
cell -> job mapping that produced it is implicit. This reconstructs each cell
from the job artifacts and reports, per cell, whether the reconstruction
matches the canonical P/R/C and which tasks are responsible when it does not.

Usage: python3 scripts/diag_cell_provenance.py [MODEL] [TIER]
       (no args = summary over every cell; args = per-task detail for one cell)
"""
import glob, json, os, re, sys, collections, datetime

POOL = "tasks_kimi24"
CANON = "data/table_merged_standard.json"
VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")
SHORT = {"PASS(efficient)": "P", "FAIL(regressed)": "R", "FAIL(correctness)": "C"}
MODEL = [("sol", "GPT-5.6 Sol"), ("terra", "GPT-5.6 Terra"), ("luna", "GPT-5.6 Luna"),
         ("fable5", "Claude Fable 5"), ("fable-5", "Claude Fable 5"),
         ("opus5", "Claude Opus 5"), ("opus-5", "Claude Opus 5"),
         ("opus48", "Claude Opus 4.8"), ("opus-4-8", "Claude Opus 4.8"),
         ("sonnet5", "Claude Sonnet 5"), ("sonnet-5", "Claude Sonnet 5"),
         ("grok", "Grok-4.5"), ("kimi", "Kimi-K3")]
TIERTOK = [("ultra", "ultra"), ("xhigh", "xhigh"), ("max", "max"),
           ("med", "medium"), ("high", "high")]


def pool_tasks():
    return sorted(os.path.basename(d).replace("perfprep-", "")
                  for d in glob.glob(f"{POOL}/perfprep-*"))


def cell_of(job):
    j = job.lower()
    m = next((v for k, v in MODEL if k in j), None)
    t = next((v for k, v in TIERTOK if k in j), None)
    return (m, t or "default") if m else None


def all_trials():
    """(model,tier) -> task -> [(verdict, job, mtime)] — every candidate trial."""
    tasks = pool_tasks()
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for td in glob.glob("jobs/*/perfprep-*__*"):
        job = td.split("/")[1]
        cell = cell_of(job)
        if not cell:
            continue
        nm = os.path.basename(td).split("__")[0].replace("perfprep-", "")
        task = next((t for t in tasks if t.startswith(nm) or nm.startswith(t)), None)
        if not task:
            continue
        so = f"{td}/verifier/test-stdout.txt"
        try:
            m = VERD.search(open(so, errors="replace").read())
        except OSError:
            continue
        if m:
            out[cell][task].append((SHORT[m.group(0)], job, os.path.getmtime(so)))
    return out


def main():
    trials = all_trials()
    canon = {(r["model"], r.get("tier")): r for r in json.load(open(CANON))}
    tasks = pool_tasks()

    if len(sys.argv) > 2:                     # per-task detail for one cell
        key = (sys.argv[1], sys.argv[2])
        c = canon.get(key)
        print(f"=== {key}  canonical: "
              f"{'n=%d P=%d R=%d C=%d' % (c['n'], c['P'], c['R'], c['C']) if c else 'NOT IN CANONICAL'}")
        for t in tasks:
            got = trials[key].get(t, [])
            got.sort(key=lambda x: -x[2])
            when = lambda ts: datetime.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")
            s = "  ".join(f"{v}@{j}({when(ts)})" for v, j, ts in got[:4]) or "-- none --"
            print(f"  {t[:34]:36}{s}")
        return

    print(f"{'model':18}{'tier':8}{'canon':>16}{'latest-wins':>16}{'any-trial':>14}  status")
    for key, c in sorted(canon.items()):
        per = trials.get(key, {})
        # strategy A: latest trial per task
        A = collections.Counter()
        for t, lst in per.items():
            A[max(lst, key=lambda x: x[2])[0]] += 1
        # strategy B: task counted if ANY trial exists (verdict = latest)
        nA = sum(A.values())
        cs = f"n={c['n']} {c['P']}/{c['R']}/{c['C']}"
        as_ = f"n={nA} {A['P']}/{A['R']}/{A['C']}"
        ok = (c["n"], c["P"], c["R"], c["C"]) == (nA, A["P"], A["R"], A["C"])
        print(f"{key[0]:18}{str(key[1]):8}{cs:>16}{as_:>16}{'':>14}  "
              f"{'MATCH' if ok else 'DIFF'}")


if __name__ == "__main__":
    main()
