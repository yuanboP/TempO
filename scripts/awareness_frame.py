"""The stage-of-first-awareness frame, derived rather than hand-frozen.

The paper carried \\NStageN{327} while the committed data/stage_final.json held
359 rows, and nobody could say which was authoritative: the 327 lived only in an
uncommitted working copy, so any rerun of stage_aggregate.py silently changed the
paper's denominator. Freezing a number does not fix that. Freezing the *rule*
does, so this script derives every awareness macro from committed inputs:

    data/stage_final.json        the coded trajectories (stage_aggregate.py)
    data/trial_verdicts.json     the verdict each trial received
    pool24_map.EXCLUDED          tasks dropped from scoring

The frame is a regrouping of the scored pool, so a task dropped from scoring on
construct-validity grounds must leave here too, or the mechanism story is told
about tasks the results section no longer counts.

Run it to print the macros and check them against numbers.tex.
Usage: python3 scripts/awareness_frame.py [--check]
"""
import collections
import json
import math
import re
import sys

sys.path.insert(0, "scripts")
from pool24_map import EXCLUDED

STAGE = "data/stage_final.json"
VERDICTS = "data/trial_verdicts.json"
MACROS = "paper/aaai-v9-strictframe/numbers.tex"


def fisher_right(a, b, c, d):
    """One-sided Fisher exact for [[a,b],[c,d]], P(X >= a)."""
    n = a + b + c + d
    row1, col1 = a + b, a + c
    lo, hi = max(0, col1 - (n - row1)), min(row1, col1)
    denom = math.comb(n, col1)
    return sum(math.comb(row1, x) * math.comb(n - row1, col1 - x)
               for x in range(a, hi + 1)) / denom


def frame():
    rows = [r for r in json.load(open(STAGE)) if r["task"] not in EXCLUDED]
    verdicts = json.load(open(VERDICTS))
    matched = [r for r in rows if r["trial"] in verdicts]
    # correctness failures are outside the outcome-conditioned comparison: the
    # question is whether noticing helps a CORRECT solution stay efficient
    graded = [r for r in matched if verdicts[r["trial"]] in ("P", "R")]
    g = collections.defaultdict(collections.Counter)
    for r in graded:
        g["aware" if r["stage"] != "none" else "blind"][verdicts[r["trial"]]] += 1
    aware, blind = g["aware"], g["blind"]
    return {
        "rows": rows, "matched": matched, "graded": graded,
        "aware": aware, "blind": blind,
        "NStageN": len(rows),
        "NStageRot": len(graded),
        "NStageAware": sum(1 for r in rows if r["stage"] != "none") / len(rows),
        "NStageAwareRot": aware["R"] / (aware["P"] + aware["R"]),
        "NStageBlindRot": blind["R"] / (blind["P"] + blind["R"]),
        "p": fisher_right(blind["R"], blind["P"], aware["R"], aware["P"]),
    }


def main():
    f = frame()
    pct = lambda v: f"{round(100 * v)}\\%"
    macros = {
        "NStageN": str(f["NStageN"]),
        "NStageRot": str(f["NStageRot"]),
        "NStageAware": pct(f["NStageAware"]),
        "NStageAwareRot": pct(f["NStageAwareRot"]),
        "NStageBlindRot": pct(f["NStageBlindRot"]),
    }
    print(f"coded trajectories on scored tasks : {f['NStageN']}"
          f"   (dropped {len(EXCLUDED)} tasks' trials)")
    print(f"matched to a verdict               : {len(f['matched'])}")
    print(f"efficient-or-cost-gap (Fisher n)   : {f['NStageRot']}")
    print(f"signal present : P={f['aware']['P']:3} R={f['aware']['R']:3} "
          f"rot={f['NStageAwareRot']:.0%}")
    print(f"no signal      : P={f['blind']['P']:3} R={f['blind']['R']:3} "
          f"rot={f['NStageBlindRot']:.0%}")
    print(f"one-sided Fisher p = {f['p']:.4f}")
    stages = collections.Counter(r["stage"] for r in f["rows"])
    print("stages:", dict(sorted(stages.items())))

    print("\nmacros:")
    for k, v in macros.items():
        print(f"  \\newcommand{{\\{k}}}{{{v}}}")

    if "--check" in sys.argv:
        text = open(MACROS).read()
        bad = []
        for k, v in macros.items():
            m = re.search(r"\\newcommand\{\\" + k + r"\}\{([^}]*)\}", text)
            if not m:
                bad.append((k, "absent", v))
            elif m.group(1) != v:
                bad.append((k, m.group(1), v))
        print("\nDRIFT vs numbers.tex:",
              "none" if not bad else "\n  " + "\n  ".join(
                  f"\\{k}: paper {have!r} != data {want!r}" for k, have, want in bad))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
