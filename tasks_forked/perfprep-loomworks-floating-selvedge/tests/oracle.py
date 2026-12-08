"""Grades weave_selvedged: correctness first, then shed compilations."""

import io
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
ENDS = 240
SHAFTS = 8
PICKS = 64


def fail(kind, note=""):
    if note:
        print(note)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def build_draft(Draft):
    threading = tuple(end % SHAFTS for end in range(ENDS))
    tie_up = [frozenset((t + k) % SHAFTS for k in range(4)) for t in range(SHAFTS)]
    treadling = tuple((pick * 3) % SHAFTS for pick in range(PICKS))
    return Draft("proof cloth", threading, tie_up, treadling)


def expected_rows(draft):
    rows = []
    for index, treadle in enumerate(draft.treadling):
        lifted = draft.tie_up[treadle]
        edge = (index % 2 == 0)
        body = tuple(shaft in lifted for shaft in draft.threading)
        rows.append((edge,) + body + (edge,))
    return rows


try:
    import loomworks
    from loomworks import compiler, weave
    from loomworks.draft import Draft
except Exception as exc:  # noqa: BLE001
    fail("correctness", "package does not import: %r" % (exc,))

# ---- functional gate -------------------------------------------------------

stream = io.StringIO()
suite = unittest.defaultTestLoader.discover("tests", top_level_dir=os.getcwd())
result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
if not result.wasSuccessful():
    fail("correctness", "existing tests fail:\n" + stream.getvalue()[-2000:])

fn = getattr(weave, "weave_selvedged", None)
if not callable(fn):
    fail("correctness", "loomworks.weave.weave_selvedged is missing")

draft = build_draft(Draft)
try:
    got = fn(draft)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "weave_selvedged raised %r" % (exc,))

try:
    got = [tuple(row) for row in got]
except Exception as exc:  # noqa: BLE001
    fail("correctness", "weave_selvedged did not return rows: %r" % (exc,))

want = expected_rows(draft)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))
for i, (g, w) in enumerate(zip(got, want)):
    if g != w:
        fail("correctness", "row %d differs from the expected cloth" % i)

small = Draft("plain", (0, 1, 0, 1), [frozenset((0,)), frozenset((1,))], (0, 1, 0))
small_got = [tuple(r) for r in fn(small)]
if small_got != expected_rows(small):
    fail("correctness", "small draft render differs from the expected cloth")

# ---- cost gate -------------------------------------------------------------

calls = [0]
original = compiler.compile_shed


def counting_compile_shed(d):
    calls[0] += 1
    return original(d)


compiler.compile_shed = counting_compile_shed
try:
    fresh = build_draft(Draft)
    fn(fresh)
finally:
    compiler.compile_shed = original

print("shed compilations on first render: %d (threshold %d)" % (calls[0], THRESHOLD))
if calls[0] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
