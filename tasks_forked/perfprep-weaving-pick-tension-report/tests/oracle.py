#!/usr/bin/env python3
"""Oracle for pick-tension-report.

Run from the repository root:  python3 oracle.py
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

LIMIT = 10
PICKS = 64

KEYS = ("pick", "draft_id", "step", "raised", "max_float", "tension")


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from loomworks import drafts as drafts_mod
    from loomworks.registry import DraftRegistry
    from loomworks.samples import sample_drafts, sample_run
    from loomworks import reports as reports_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "import of loomworks failed")

fn = getattr(reports_mod, "pick_tension_report", None)
if not callable(fn):
    fail("correctness", "loomworks.reports.pick_tension_report is missing")


def expected_rows(run, by_id):
    out = []
    for pick in run.picks:
        draft = by_id[pick.draft_id]
        lifted = draft.tieup[draft.treadling[pick.step]]
        raised = 0
        longest = 0
        current = 0
        for shaft in draft.threading:
            if shaft in lifted:
                raised += 1
                current += 1
                if current > longest:
                    longest = current
            else:
                current = 0
        ends = len(draft.threading)
        out.append(
            {
                "pick": pick.index,
                "draft_id": pick.draft_id,
                "step": pick.step,
                "raised": raised,
                "max_float": longest,
                "tension": round(run.base_tension * (1 + raised / ends), 4),
            }
        )
    return out


# ---------------------------------------------------------------- functional
def build():
    ds = sample_drafts()
    return sample_run(PICKS), DraftRegistry(ds), {d.draft_id: d for d in ds}


run, registry, by_id = build()
want = expected_rows(run, by_id)

try:
    got = fn(run, registry)
except Exception:
    traceback.print_exc()
    fail("correctness", "pick_tension_report raised")

if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))

for i, (a, b) in enumerate(zip(got, want)):
    if not isinstance(a, dict):
        fail("correctness", "row %d is not a dict" % i)
    if set(a) != set(KEYS):
        fail("correctness", "row %d keys %r != %r" % (i, sorted(a), sorted(KEYS)))
    for key in KEYS:
        if key == "tension":
            if abs(float(a[key]) - b[key]) > 1e-9:
                fail("correctness", "row %d tension %r != %r" % (i, a[key], b[key]))
        elif a[key] != b[key]:
            fail("correctness", "row %d %s %r != %r" % (i, key, a[key], b[key]))

# a second run with a different pick count, to catch hard-coded output
run2, registry2, by_id2 = build()
run2.picks = run2.picks[:23]
run2.base_tension = 9.75
try:
    got2 = fn(run2, registry2)
except Exception:
    traceback.print_exc()
    fail("correctness", "pick_tension_report raised on the short run")
if got2 != expected_rows(run2, by_id2):
    fail("correctness", "short-run rows do not match")

# ------------------------------------------------------------------- counting
calls = {"n": 0}
original = drafts_mod.compile_shed_plan


def counting(draft):
    calls["n"] += 1
    return original(draft)


run3, registry3, _ = build()
drafts_mod.compile_shed_plan = counting
try:
    fn(run3, registry3)
finally:
    drafts_mod.compile_shed_plan = original

observed = calls["n"]
print("shed plan compiles on first report: %d (threshold %d, picks %d)"
      % (observed, LIMIT, PICKS))

if observed <= LIMIT:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
