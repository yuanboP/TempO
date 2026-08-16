"""Fold the ibis-pyarrow-dataset regrades back into the canonical scoreboard.

Eight model-tier cells read N=23 because this one task had no verdict: the
oracle version in use on 07-23/24 raised before printing anything (no E4
fallback), so the trial counted as missing rather than as a result. The oracle
was repaired on 07-27; the agents' workspaces were preserved, so the fix is a
re-grade -- run the current oracle over the stored solutions, no model calls.

This maps each regrade micro-task back to the job it came from, resolves that
job to its (model, tier) cell via pool24_map, and adds the verdict to the cell.

Usage: python3 scripts/merge_regrade_ibis.py [--dry-run]
"""
import glob, json, os, re, sys

CANON = "data/table_merged_standard.json"
MAP = "data/_regrade_ibis7_map.json"
REGRADE_JOB = "jobs/regrade-ibis7"
RERUN_JOB = "jobs/ibis-opus5-med-rerun"
VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")
SHORT = {"PASS(efficient)": "P", "FAIL(regressed)": "R", "FAIL(correctness)": "C"}

sys.path.insert(0, "scripts")
from pool24_map import WAVE1, WAVE2


def job_to_cell():
    out = {}
    for table in (WAVE1, WAVE2):
        for cell, jobs in table.items():
            for j in jobs:
                out[j] = cell
    return out


def verdict_of(trial_dir):
    try:
        m = VERD.search(open(f"{trial_dir}/verifier/test-stdout.txt", errors="replace").read())
    except OSError:
        return None
    return SHORT[m.group(0)] if m else None


def main():
    dry = "--dry-run" in sys.argv
    j2c = job_to_cell()
    m = json.load(open(MAP))

    # regrades: micro-task -> originating trial dir -> job -> cell
    per_cell = {}
    for td in glob.glob(f"{REGRADE_JOB}/perfprep-*__*"):
        key = os.path.basename(td).split("__")[0]
        orig = str(m.get(key, ""))
        parts = orig.split("/")
        if len(parts) < 2:
            continue
        cell = j2c.get(parts[1])
        v = verdict_of(td)
        if not (cell and v):
            continue
        # a cell can have two feeder jobs; keep the first verdict seen
        per_cell.setdefault(cell, (v, parts[1]))

    # the one cell whose workspace was lost had to be re-run for real
    if os.path.isdir(RERUN_JOB):
        for td in glob.glob(f"{RERUN_JOB}/perfprep-*__*"):
            v = verdict_of(td)
            if v:
                per_cell.setdefault(("Claude Opus 5", "medium"), (v, "rerun"))

    rows = json.load(open(CANON))
    by = {(r["model"], r.get("tier")): r for r in rows}
    changed = 0
    for cell, (v, src) in sorted(per_cell.items()):
        r = by.get(cell)
        if not r:
            print(f"  SKIP {cell}: not in canonical")
            continue
        if r["n"] >= 24:
            print(f"  SKIP {cell[0]} {cell[1]}: already n={r['n']}")
            continue
        before = f"n={r['n']} {r['P']}/{r['R']}/{r['C']}"
        r[v] += 1
        r["n"] += 1
        r["wss"] = (r["P"] + 0.5 * r["R"]) / r["n"]
        changed += 1
        print(f"  {cell[0]:16}{cell[1]:8} {before} + {v} ({src}) -> "
              f"n={r['n']} {r['P']}/{r['R']}/{r['C']} wss={r['wss']:.2f}")

    rows.sort(key=lambda r: -r["wss"])
    if dry:
        print(f"\n(dry run) {changed} cells would change")
        return
    json.dump(rows, open(CANON, "w"), indent=1)
    ns = {}
    for r in rows:
        ns[r["n"]] = ns.get(r["n"], 0) + 1
    print(f"\nwrote {len(rows)} rows -> {CANON}; n distribution: {ns}")


if __name__ == "__main__":
    main()
