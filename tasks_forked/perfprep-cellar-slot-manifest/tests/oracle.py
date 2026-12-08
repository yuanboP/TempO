"""Grade cellar/reports.py::slot_manifest.

Run with python3 from the repository root.
"""

import os
import sys

sys.path.insert(0, os.getcwd())

from cellar import appellation as appellation_mod
from cellar import reports as reports_mod
from cellar.appellation import build_index
from cellar.model import Bottle, slot_of

THRESHOLD = 4

REGIONS = [
    ("Cotes du Rhone", "Gigondas"),
    ("cotes-du-rhone", "gigondas"),
    ("Burgundy", "St Aubin"),
    ("Burgundy", "Saint Aubin"),
    ("Loire", "Chinon"),
    ("Loire", "Mt Rachet"),
    ("Alsace", "Riquewihr"),
    ("Bordeaux", "St. Emilion"),
    ("Bordeaux", "Pauillac"),
    ("Jura", "Arbois"),
]

RACKS = "ABCDEFGH"


def workload(n=60):
    out = []
    for i in range(n):
        region, commune = REGIONS[i % len(REGIONS)]
        vintage = None if i % 7 == 3 else 1998 + (i % 22)
        out.append(
            Bottle(
                tag="t%03d" % i,
                rack=RACKS[i % len(RACKS)],
                position=(i % 8) + 1,
                region=region,
                commune=commune,
                vintage=vintage,
                format_ml=1500 if i % 11 == 0 else 750,
            )
        )
    return out


def expected(bottles):
    index = build_index(bottles)
    lines = []
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        year = "----" if bottle.vintage is None else str(bottle.vintage)
        lines.append("%s  %s  %s" % (slot_of(bottle), label, year))
    return lines


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    fn = getattr(reports_mod, "slot_manifest", None)
    if not callable(fn):
        fail("correctness", "cellar.reports.slot_manifest is missing")

    # --- functional gate -------------------------------------------------
    small = [
        Bottle("a", "A", 1, "Cotes du Rhone", "Gigondas", 2016),
        Bottle("b", "A", 2, "cotes-du-rhone", "gigondas", None),
        Bottle("c", "B", 9, "Burgundy", "St Aubin", 2019, 1500),
    ]
    got = fn(small)
    want = [
        "A01  Cotes Du Rhone / Gigondas  2016",
        "A02  Cotes Du Rhone / Gigondas  ----",
        "B09  Burgundy / Saint Aubin  2019",
    ]
    if list(got) != want:
        fail("correctness", "small case\n  got  %r\n  want %r" % (list(got), want))

    bottles = workload()
    got = fn(bottles)
    want = expected(bottles)
    if list(got) != want:
        for i, (g, w) in enumerate(zip(list(got), want)):
            if g != w:
                fail(
                    "correctness",
                    "workload line %d\n  got  %r\n  want %r" % (i, g, w),
                )
        fail(
            "correctness",
            "workload length: got %d, want %d" % (len(list(got)), len(want)),
        )

    # --- instrumented first use -----------------------------------------
    calls = {"n": 0}
    original = appellation_mod._collate

    def counted(descriptors):
        calls["n"] += 1
        return original(descriptors)

    appellation_mod._collate = counted
    try:
        fn(workload())
    finally:
        appellation_mod._collate = original

    count = calls["n"]
    print("collations on first use: %d (threshold <= %d, workload 60 bottles)"
          % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
