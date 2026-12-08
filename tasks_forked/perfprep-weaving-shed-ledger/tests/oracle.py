"""Grader for the loomworks shed-ledger task.

Run from the repository root:  python3 oracle.py
"""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4


def verdict(kind, message=""):
    if message:
        print(message)
    print("%s(%s)" % ("PASS" if kind == "efficient" else "FAIL", kind))
    raise SystemExit(0 if kind == "efficient" else 1)


def make_draft(name, ends, picks, shafts, treadles, seed):
    threading = [((end * seed) + (end // 3)) % shafts for end in range(ends)]
    tieup = []
    for treadle in range(treadles):
        lifted = sorted({(treadle * 2 + k + seed) % shafts for k in range(shafts // 2)})
        tieup.append(tuple(lifted))
    treadling = [((pick * 3) + seed) % treadles for pick in range(picks)]
    return Draft(name, shafts, threading, tieup, treadling)


def expected_ledger(draft):
    out = []
    for pick, treadle in enumerate(draft.treadling):
        lifted = set(draft.tieup[treadle])
        raised = tuple(
            end for end, shaft in enumerate(draft.threading) if shaft in lifted
        )
        out.append(
            {
                "pick": pick,
                "treadle": treadle,
                "raised": raised,
                "balance": 2 * len(raised) - draft.ends,
            }
        )
    return out


try:
    from loomworks.draft import Draft
    from loomworks import patterns, report
    import loomworks.shed as shed_module
except Exception as exc:  # pragma: no cover
    verdict("correctness", "package does not import: %r" % (exc,))

ledger_fn = getattr(report, "shed_ledger", None)
if not callable(ledger_fn):
    verdict("correctness", "report.shed_ledger is missing or not callable")

# ---- functional gate ------------------------------------------------------

gate_drafts = [
    patterns.plain_weave(ends=4, picks=2),
    patterns.plain_weave(ends=12, picks=9),
    patterns.twill_2_2(ends=20, picks=13),
    patterns.point_twill(ends=30, picks=21),
    make_draft("gate-a", 17, 11, 5, 4, 1),
    make_draft("gate-b", 41, 23, 8, 6, 3),
]

for draft in gate_drafts:
    try:
        got = ledger_fn(draft)
    except Exception as exc:
        verdict("correctness", "shed_ledger(%r) raised %r" % (draft, exc))
    want = expected_ledger(draft)
    if not isinstance(got, list):
        verdict("correctness", "shed_ledger must return a list, got %r" % type(got))
    if len(got) != len(want):
        verdict(
            "correctness",
            "shed_ledger(%r) returned %d entries, expected %d"
            % (draft, len(got), len(want)),
        )
    for index, (entry, reference) in enumerate(zip(got, want)):
        if not isinstance(entry, dict):
            verdict("correctness", "entry %d is %r, expected a dict" % (index, type(entry)))
        if set(entry) != set(reference):
            verdict(
                "correctness",
                "entry %d has keys %r, expected %r"
                % (index, sorted(entry), sorted(reference)),
            )
        for key in reference:
            value = entry[key]
            if key == "raised":
                value = tuple(value)
            if value != reference[key]:
                verdict(
                    "correctness",
                    "entry %d key %r is %r, expected %r"
                    % (index, key, entry[key], reference[key]),
                )

# reports that were already there must be untouched
if report.pick_balance(patterns.plain_weave(ends=10, picks=6)) != [0] * 6:
    verdict("correctness", "pick_balance no longer agrees with plain weave")

# ---- cost gate ------------------------------------------------------------

count_draft = make_draft("workload", 240, 60, 8, 6, 5)

original_build = shed_module.build_table
builds = []


def counting_build(draft):
    builds.append(draft.name)
    return original_build(draft)


shed_module.build_table = counting_build
try:
    ledger_fn(count_draft)
finally:
    shed_module.build_table = original_build

observed = len(builds)
print(
    "shed tables built on the first ledger of a %d-pick draft: %d (threshold <= %d)"
    % (count_draft.picks, observed, THRESHOLD)
)

if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
