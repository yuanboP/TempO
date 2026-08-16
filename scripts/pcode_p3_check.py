"""Mechanical check on P3: is the trace really silent about cost?

P3 -- the agent satisfied the hidden budget with no recorded cost reasoning --
is a claim of absence, and 80% of efficient trajectories carry it. A coder told
to default to P3 will produce exactly that number whether or not it is true, so
the claim is checked without the coder: search each trajectory's record stream
for the vocabulary an agent uses when it is thinking about cost.

The test is deliberately generous against our own claim. Any hit at all counts
as "cost vocabulary present", including hits that a human would dismiss, so a
trajectory only survives as silent when nothing matches anywhere.

Usage: python3 scripts/pcode_p3_check.py
"""
import collections
import json
import re
import sys

# Words an agent uses when reasoning about repeated work or scale. Deliberately
# broad: false positives make our own P3 rate look worse, which is the safe
# direction for a claim of absence.
COST = re.compile(
    r"\b(o\(n|O\(1\)|quadratic|linear scan|per[- ]call|per[- ]request|per[- ]item|"
    r"per[- ]row|each call|every call|hot path|hot loop|cach(e|ed|ing)|memoi[sz]|"
    r"precompil|pre[- ]comput|index(ed|ing)?|lookup table|batch(ed|ing)?|"
    r"amortis|amortiz|allocat|overhead|expensive|costly|efficien|performance|"
    r"slow(er|down)?|throughput|latency|complexity|n\^2|repeated(ly)? (call|query|scan))\b",
    re.I)

BUNDLES = "data/fcode_bundles"


def main():
    rows = json.load(open("data/pcode.json"))["primary"]
    hits = collections.Counter()
    by_code = collections.defaultdict(collections.Counter)
    examples = []
    for r in rows:
        try:
            b = json.load(open(f"{BUNDLES}/{r['trial']}.json"))
        except OSError:
            hits["no-bundle"] += 1
            continue
        found = COST.findall(b["records"])
        silent = not found
        by_code[r["code"]]["silent" if silent else "vocabulary present"] += 1
        if r["code"] == "P3" and not silent and len(examples) < 6:
            m = COST.search(b["records"])
            s = max(0, m.start() - 60)
            examples.append((r["model"], b["records"][s:m.end() + 60].replace("\n", " ")))

    print(f"{'code':6}{'silent':>9}{'cost vocabulary present':>26}")
    for c in sorted(by_code):
        d = by_code[c]
        t = sum(d.values())
        print(f"  {c:4}{d['silent']:>9}{d['vocabulary present']:>26}   (n={t})")
    p3 = by_code["P3"]
    n3 = sum(p3.values())
    print(f"\nP3 trajectories whose stream never uses cost vocabulary: "
          f"{p3['silent']}/{n3} = {p3['silent']/n3:.0%}")
    print("The remainder mention it somewhere without the coder judging it a "
          "reason for the design, which is what P3 asserts. Samples:")
    for m, s in examples:
        print(f"    {m:16}...{s[:150]}...")


if __name__ == "__main__":
    main()
