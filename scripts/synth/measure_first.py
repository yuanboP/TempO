"""Measure before verifying, so the measured call is the cold one.

Nine reviewers, on nine different tasks, found the same hole: the cost gate ran
after the functional gate, on a workload that was content-identical to the one the
functional gate had just used. An implementation that memoises across calls is then
measured warm and scores nothing, while being fully naive on a first call.

Rebuilding the workload does not help -- the reviewers checked -- because a memo
keyed on content hits anyway. Ordering does: if the measured call is the first call
that workload has ever seen, a cold memo has to do the work, and the work is
counted.

So each oracle becomes

    setup
    measure          (instrument, run once, record `observed`; emit nothing)
    functional gate  (emits FAIL(correctness) if the answer is wrong)
    decide           (FAIL(regressed) above the threshold, else PASS)

which also puts the verdicts in the right precedence: a wrong answer is a
correctness failure whatever it cost.

    python3 scripts/synth/measure_first.py [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

PY_FUNCTIONAL = "# ---------------------------------------------------------------- functional gate"
PY_COST = "# ---------------------------------------------------------------- cost gate"
JS_FUNCTIONAL = "// ------------------------------------------------------------ functional gate"
JS_COST = "// ------------------------------------------------------------ cost gate"


def reorder(oracle: str, functional_marker: str, cost_marker: str) -> tuple[str, str]:
    """Return (rewritten oracle, note) with the measurement moved ahead of the gate."""
    if functional_marker not in oracle or cost_marker not in oracle:
        return oracle, "no markers"
    head, _, rest = oracle.partition(functional_marker)
    functional, _, cost = rest.partition(cost_marker)

    # the measurement is everything in the cost section up to the first NOTE it
    # prints; the prints and the verdict stay at the end
    report = re.search(r"^(print\(f?\"NOTE|console\.log\(\s*$|console\.log\(`NOTE)",
                       cost, re.M)
    if not report:
        return oracle, "no report line"
    measure, decide = cost[:report.start()], cost[report.start():]

    return (head
            + cost_marker.replace("cost gate", "cost gate, measured first so the\n"
                                  + ("# " if functional_marker.startswith("#") else "// ")
                                  + "call that is counted is the one nothing has warmed")
            + measure
            + functional_marker
            + functional
            + decide), "reordered"


def main():
    dry = "--dry-run" in sys.argv
    done = []
    for path in sorted(glob.glob("tasks_synth/perfprep-*/tests/oracle.*")):
        body = open(path).read()
        if path.endswith(".py"):
            new, note = reorder(body, PY_FUNCTIONAL, PY_COST)
        else:
            new, note = reorder(body, JS_FUNCTIONAL, JS_COST)
        task = path.split("/")[1]
        if note != "reordered":
            print(f"  skipped {task}: {note}")
            continue
        done.append((task, path, new))

    print(f"\n  {len(done)} oracles reordered" + (" (dry run)" if dry else ""))
    if dry:
        return
    # the generators are the source of truth, so patch there and rebuild
    for task, path, new in done:
        slug = task.replace("perfprep-", "")
        gen = next((g for g in glob.glob(os.path.join(HERE, "t[0-9][0-9]_*.py"))
                    if f'slug="{slug}"' in open(g).read()), None)
        if gen is None:
            print(f"  no generator for {slug}")
            continue
        source = open(gen).read()
        old_oracle = open(path).read()
        if old_oracle.strip() not in source:
            # the generator holds the oracle without the trailing newline the file has
            trimmed = old_oracle.rstrip("\n")
            if trimmed not in source:
                print(f"  could not locate the oracle inside {os.path.basename(gen)}")
                continue
            source = source.replace(trimmed, new.rstrip("\n"))
        else:
            source = source.replace(old_oracle.strip(), new.strip())
        open(gen, "w").write(source)
    print("  generators patched; run build_all.py")


if __name__ == "__main__":
    main()
