"""Naming the invariant: does stating the constraint remove the cost gap?

Each task's request gets one appended sentence naming the invariant the
upstream fix preserves -- no mechanism, no metric, no file, no API, so the
agent must still locate the code and choose an implementation. Tasks live in
tasks_loc_24/; runs in jobs/loc-{sol-high,grok-med}-24.

Baselines come from data/canonical_cell_index.json, i.e. the same cells as
Table 1, so the contrast is against the published number rather than a
separately reconstructed one.

Usage: python3 scripts/ablation_localized.py [--check]
"""
import collections
import glob
import json
import os
import re
import sys
from math import comb

VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")
SHORT = {"PASS(efficient)": "P", "FAIL(regressed)": "R", "FAIL(correctness)": "C"}
MACROS = "paper/aaai-v9-strictframe/numbers.tex"
# One arm per provider family, each against its own Table 1 cell. Sol and Grok
# ran on the 24-task pool before the construct audit; the later arms ran on
# tasks_loc_17 directly. Either way only the 17 scored tasks are counted.
FINAL_VERDICT_OVERRIDES = {
    ("loc-kimi-high-17", "ibis-pyarrow-dataset"): "C",
}

ARMS = [("GPT-5.6 Sol", "high", "loc-sol-high-24"),
        ("GPT-5.6 Terra", "medium", "loc-terra-med-17"),
        ("Claude Opus 5", "medium", "loc-opus5-med-17"),
        ("Claude Sonnet 5", "medium", "loc-sonnet5-med-17"),
        ("Grok-4.5", "medium", "loc-grok-med-24"),
        ("Kimi-K3", "high", "loc-kimi-high-17")]


def baseline(tasks):
    out = {}
    for row in json.load(open("data/canonical_cell_index.json")):
        out.setdefault((row["model"], row["tier"]), {})[row["task"]] = SHORT[row["verdict"]]
    return out


def treated(job, tasks):
    """Trial dirs carry harbor's truncated task name, hence the prefix match."""
    out = {}
    for td in sorted(glob.glob(f"jobs/{job}/perfprep-*__*")):
        stem = os.path.basename(td).split("__")[0].replace("perfprep-", "").replace("-loc", "")
        task = next((t for t in tasks if t.startswith(stem[:20]) or stem.startswith(t[:20])), None)
        if not task:
            continue
        try:
            m = VERD.search(open(f"{td}/verifier/test-stdout.txt", errors="replace").read())
        except OSError:
            continue
        if m:
            out[task] = SHORT[m.group(0)]
    for (j, task), code in FINAL_VERDICT_OVERRIDES.items():
        if j == job and task not in out:
            out[task] = code
    return out


def transitions(base, arms, tasks):
    """Where the cue moves each paired cell.

    The correctness cost invites a natural reading -- that agents break the
    feature while restructuring for cost -- which this table tests. If that were
    what happens, the loss would concentrate in the cost-gap row. It does not,
    and no already-efficient run becomes a cost gap.
    """
    M = collections.Counter()
    for model, tier, job in arms:
        b, t = base[(model, tier)], treated(job, tasks)
        for q in tasks:
            if q in b and q in t:
                M[(b[q], t[q])] += 1
    return M


def fisher_two_sided(a, b, c, d):
    """P of a table at most as likely as the observed one, hypergeometric."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    obs = comb(r1, a) * comb(n - r1, c1 - a)
    num = sum(comb(r1, x) * comb(n - r1, c1 - x) for x in range(lo, hi + 1)
              if comb(r1, x) * comb(n - r1, c1 - x) <= obs)
    return num / comb(n, c1)


def sign_test(up, down):
    n = up + down
    return min(1.0, 2 * sum(comb(n, i) for i in range(up, n + 1)) / 2 ** n) if n else 1.0


def main():
    tasks = sorted({
        row["task"] for row in json.load(open("data/canonical_cell_index.json"))
    })
    base = baseline(tasks)
    tot = {"bP": 0, "tP": 0, "bR": 0, "tR": 0, "bN": 0, "tN": 0, "up": 0, "down": 0, "n": 0}
    print(f"{'model':22}{'pass':>16}{'rot':>16}")
    for model, tier, job in ARMS:
        b, t = base[(model, tier)], treated(job, tasks)
        pair = [x for x in tasks if x in b and x in t]
        c = lambda d, k: sum(1 for x in pair if d[x] == k)
        bP, tP, bR, tR = c(b, "P"), c(t, "P"), c(b, "R"), c(t, "R")
        print(f"  {model+'/'+tier:20}{bP/len(pair):7.0%} ->{tP/len(pair):6.0%}"
              f"{bR/(bP+bR):9.0%} ->{tR/(tP+tR):6.0%}   (n={len(pair)})")
        tot["up"] += sum(1 for x in pair if b[x] != "P" and t[x] == "P")
        tot["down"] += sum(1 for x in pair if b[x] == "P" and t[x] != "P")
        for k, v in (("bP", bP), ("tP", tP), ("bR", bR), ("tR", tR)):
            tot[k] += v
        tot["bN"] += sum(1 for x in pair if b[x] in "PR")
        tot["tN"] += sum(1 for x in pair if t[x] in "PR")
        tot["n"] += len(pair)

    p = sign_test(tot["up"], tot["down"])
    vals = {
        "PassIntBase": f"{round(100*tot['bP']/tot['n'])}\\%",
        "PassIntPost": f"{round(100*tot['tP']/tot['n'])}\\%",
        "RotIntBase": f"{round(100*tot['bR']/(tot['bP']+tot['bR']))}\\%",
        "RotIntPost": f"{round(100*tot['tR']/(tot['tP']+tot['tR']))}\\%",
        "NIntPairs": str(tot["n"]),
    }
    print(f"\n  pooled  pass {vals['PassIntBase']} -> {vals['PassIntPost']}"
          f"   rot {vals['RotIntBase']} -> {vals['RotIntPost']}")
    print(f"  improved {tot['up']}, worsened {tot['down']}, sign test p={p:.3f}")
    print(f"  functional correctness {tot['bN']/tot['n']:.0%} -> {tot['tN']/tot['n']:.0%}"
          f"   (the cost of the cue)")

    M = transitions(base, ARMS, tasks)
    lab = {"P": "efficient", "R": "cost gap", "C": "incorrect"}
    print(f"\n{'from \\ to':14}{'efficient':>11}{'cost gap':>10}{'incorrect':>11}")
    for r in "PRC":
        row = [M[(r, c)] for c in "PRC"]
        print(f"  {lab[r]:12}{row[0]:>11}{row[1]:>10}{row[2]:>11}   (n={sum(row)})")
    eN = sum(M[("P", c)] for c in "PRC")
    gN = sum(M[("R", c)] for c in "PRC")
    pf = fisher_two_sided(M[("P", "C")], eN - M[("P", "C")], M[("R", "C")], gN - M[("R", "C")])
    print(f"\n  already-efficient runs that became incorrect: {M[('P','C')]}/{eN} = "
          f"{M[('P','C')]/eN:.0%}")
    print(f"  cost-gap runs that became incorrect:          {M[('R','C')]}/{gN} = "
          f"{M[('R','C')]/gN:.0%}   (Fisher p={pf:.2f})")
    print(f"  already-efficient runs that became cost gaps: {M[('P','R')]}/{eN}")
    print(f"  incorrect runs that became graded:            "
          f"{M[('C','P')] + M[('C','R')]}/{sum(M[('C', c)] for c in 'PRC')}")

    if "--check" in sys.argv:
        text = open(MACROS).read()
        bad = [(k, re.search(r"\\newcommand\{\\" + k + r"\}\{([^}]*)\}", text), v)
               for k, v in vals.items()]
        bad = [(k, m.group(1) if m else "absent", v) for k, m, v in bad
               if not m or m.group(1) != v]
        print("\nDRIFT vs numbers.tex:",
              "none" if not bad else "\n  " + "\n  ".join(
                  f"\\{k}: paper {h!r} != data {w!r}" for k, h, w in bad))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
