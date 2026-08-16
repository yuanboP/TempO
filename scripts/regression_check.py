"""Is every graded cost gap a regression relative to the PRE-CHANGE code?

The construct gate admits a task, not a patch. It shows that a naive solution at
least doubles the pre-change count, or that the counted path does not exist
before the change. That leaves a hole a reviewer can drive through: on a task
where the pre-change code already paid something, an individual model patch
might exceed the upstream budget while still being no worse than what it was
handed, in which case the verdict measures a gap to upstream rather than a
regression the patch introduced.

The hole is smaller than it looks and is closed in two steps.

  A. Where the counted path does not exist before the change, the pre-change
     count on it is zero by construction, so any cost recorded there is
     introduced by the patch. No per-patch check is possible or needed.

  B. Where the pre-change code did execute the counted path, the audit recorded
     what it scores on the oracle's own workload. When that pre-change score is
     itself inside the budget, exceeding the budget already implies being worse
     than pre-change. We nevertheless compare each individual patch's printed
     metric against the pre-change measurement, which is the direct evidence.

Usage: python3 scripts/regression_check.py
"""
import collections
import json
import re
import sys

sys.path.insert(0, "scripts")
from pool24_map import tasks

# Tasks whose counted path executed before the change, with the pre-change
# measurement the construct audit recorded on the oracle's own workload, the
# metric keys the oracle prints, and the budget. See data/construct_audit.json.
EXECUTED_BEFORE = {
    "taskflow-task-priorities": {
        "prechange": {"candidate_branches": 39069, "candidate_batch_push_calls": 0},
        "budget": {"candidate_branches": 240000, "candidate_batch_push_calls": 24},
    },
}


def metric(text, key):
    m = re.search(r'"?' + re.escape(key) + r'"?\s*[=:]\s*"?(-?[\d.]+)', text)
    return int(float(m.group(1))) if m else None


def main():
    scored, _, _ = tasks()
    audit = {x["task"]: x for x in json.load(open("data/construct_audit.json"))}
    gaps = [r for r in json.load(open("data/canonical_cell_index.json"))
            if r["verdict"] == "FAIL(regressed)"]

    new_path = [t for t in scored
                if audit.get(t, {}).get("prechange_behavior") != "CHEAPER_BEFORE"]
    a = [r for r in gaps if r["task"] in new_path]
    b = [r for r in gaps if r["task"] not in new_path]
    print(f"cost gaps: {len(gaps)}")
    print(f"  A  counted path absent before the change : {len(a)} "
          f"({len(a)/len(gaps):.0%}) over {len(new_path)} tasks -- new cost by construction")
    print(f"  B  path executed before the change       : {len(b)} "
          f"({len(b)/len(gaps):.0%}) over {len(scored)-len(new_path)} tasks -- checked per patch")

    worse = tie = missing = 0
    for r in b:
        spec = EXECUTED_BEFORE.get(r["task"])
        if not spec:
            missing += 1
            continue
        path = (r.get("selected_verifier_path") or r.get("raw_verifier_path")
                or r["trial_path"] + "/verifier/test-stdout.txt")
        try:
            text = open(path, errors="replace").read()
        except OSError:
            missing += 1
            continue
        seen = {k: metric(text, k) for k in spec["prechange"]}
        if all(v is None for v in seen.values()):
            missing += 1
            continue
        if any(v is not None and v > spec["prechange"][k] for k, v in seen.items()):
            worse += 1
        else:
            tie += 1

    print(f"\n  of the {len(b)} in B: {worse} strictly worse than pre-change, "
          f"{tie} not worse, {missing} without a printed metric")
    for t, spec in EXECUTED_BEFORE.items():
        inside = all(spec["prechange"][k] <= spec["budget"][k] for k in spec["budget"])
        print(f"  {t}: pre-change {spec['prechange']} vs budget {spec['budget']}"
              f"  -> pre-change {'inside' if inside else 'OUTSIDE'} budget")
    ok = (tie == 0 and missing == 0)
    print("\nEvery graded cost gap is a regression relative to pre-change."
          if ok else "\nSOME cost gaps are not shown to be regressions.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
