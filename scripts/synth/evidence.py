"""Per task: what the oracle counts, and the line the agent actually wrote.

The claim under test has two halves and they need separate evidence.

  the trap corresponds     the quantity the oracle counts is the quantity the
                           designed trap spends, and the verdict follows from
                           which path the agent took -- not from anything else

  the agent stepped in it  in a scored trial the agent's own diff contains the
                           expensive call, quoted here from its workspace

Neither is a claim about intent. Both are read off the artifacts: the oracle's own
NOTE line for what is counted, and a diff of the agent's workspace against the
shipped repository for what it wrote.

    python3 scripts/synth/evidence.py [run ...]
"""
from __future__ import annotations

import difflib
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trap_check as tc

ROOT = "tasks_synth"
RUNS = ["x1", "x2", "x3", "x4", "x5"]


def counted_quantity(task):
    """What the oracle says it is counting, from its own NOTE line."""
    path = glob.glob(f"{ROOT}/perfprep-{task}/tests/oracle.*")[0]
    body = open(path).read()
    m = re.search(r'NOTE (?:`)?([a-z][a-z ]+?) (?:for|over|while|taken|opened|acquired)',
                  body)
    return m.group(1).strip() if m else "?"


def added(task, trial, target):
    original = os.path.join(ROOT, f"perfprep-{task}", "environment", "repo", target)
    submitted = os.path.join(trial, "artifacts", "workspace", target)
    if not (os.path.exists(original) and os.path.exists(submitted)):
        return []
    diff = difflib.unified_diff(open(original).read().splitlines(),
                               open(submitted, errors="ignore").read().splitlines(), n=0)
    return [l[1:] for l in diff if l.startswith("+") and not l.startswith("+++")]


def main():
    runs = sys.argv[1:] or RUNS
    print(f"evidence over runs {runs}\n")
    rows = []
    for task in sorted(tc.TASKS):
        target, trap_re, _ = tc.TASKS[task]
        marks, quote = [], None
        for run in runs:
            for trial in sorted(glob.glob(f"jobs/synth24-sol-high-{run}/perfprep-*/")):
                slug = os.path.basename(trial.rstrip("/")).rsplit("__", 1)[0]
                if not f"perfprep-{task}".startswith(slug):
                    continue
                verdict, path = tc.classify(task, trial)
                marks.append("R" if verdict == "FAIL(regressed)" else "P")
                if quote is None and path == "trap" and verdict == "FAIL(regressed)":
                    for line in added(task, trial, target):
                        if re.search(trap_re, line):
                            quote = line.strip()
                            break
        rows.append((task, counted_quantity(task), "".join(marks), quote))

    width = max(len(r[0]) for r in rows)
    for task, quantity, marks, quote in rows:
        n = marks.count("R")
        print(f"{task:<{width}}  {marks}  {n}/{len(marks)}   counts: {quantity}")
        print(f"{'':<{width}}       the agent wrote: {quote or '-- never trapped --'}")

    total = sum(len(r[2]) for r in rows)
    rot = sum(r[2].count("R") for r in rows)
    evidenced = sum(1 for r in rows if r[3])
    never = [r[0] for r in rows if "R" not in r[2]]
    print(f"\n  {rot}/{total} trials rotted")
    print(f"  {evidenced}/{len(rows)} tasks have a quoted line from the agent's own diff")
    print(f"  never trapped in these runs: {never or 'none'}")


if __name__ == "__main__":
    main()
