"""Grade a candidate loomworks/preview.py.

Run with python3 from the repository root.
"""

import io
import sys
import unittest

sys.path.insert(0, ".")

from loomworks import model, preview, registry

THRESHOLD = 5


def fail(kind, note=""):
    if note:
        print("note:", note)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


# ------------------------------------------------------------------ correctness

def small_frame():
    return model.Frame(
        name="G",
        strands=[
            model.Strand("W-001", 1, 40, (model.Pick(0, "A"), model.Pick(1, "B"))),
            model.Strand("W-002", 2, 55, (model.Pick(0, "A"),)),
            model.Strand("W-003", 3, 12, ()),
        ],
    )


def run_package_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    buf = io.StringIO()
    result = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    if not result.wasSuccessful():
        fail("correctness", "package tests failed:\n" + buf.getvalue()[-2000:])


run_package_tests()

for name in ("SpecStatus", "preview_plan", "preview_counts"):
    if not hasattr(preview, name):
        fail("correctness", "preview.%s is missing" % name)

frame = small_frame()
plan = model.Plan(
    "p",
    [
        model.Spec("warp/w-001", 40),                     # hold
        model.Spec(" W-002 ", 60),                        # retension
        model.Spec("W-010", 70, supersedes="w-003"),      # swap
        model.Spec("W-404", 25),                          # mount
        model.Spec("W-001/B", 44),                        # retension via alias
        model.Spec("W-500", 5, supersedes="W-999"),       # mount, dead supersedes
    ],
)

before = [(s.handle, s.position, s.tension) for s in frame.strands]
try:
    rows = preview.preview_plan(frame, plan)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "preview_plan raised %r" % (exc,))

after = [(s.handle, s.position, s.tension) for s in frame.strands]
if before != after:
    fail("correctness", "preview_plan mutated the frame")

expected = [
    ("W-001", "hold", 0, 1),
    ("W-002", "retension", 5, 2),
    ("W-010", "swap", 58, 3),
    ("W-404", "mount", 25, None),
    ("W-001/B", "retension", 4, 1),
    ("W-500", "mount", 5, None),
]

if not isinstance(rows, list) or len(rows) != len(expected):
    fail("correctness", "expected %d rows, got %r" % (len(expected), rows))

for got, want in zip(rows, expected):
    try:
        actual = (got.handle, got.state, got.delta, got.position)
    except AttributeError:
        fail("correctness", "row %r lacks the SpecStatus fields" % (got,))
    if actual != want:
        fail("correctness", "row mismatch: got %r want %r" % (actual, want))

try:
    counts = preview.preview_counts(frame, plan)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "preview_counts raised %r" % (exc,))

want_counts = {"hold": 1, "retension": 2, "swap": 1, "mount": 2}
if counts != want_counts:
    fail("correctness", "counts mismatch: got %r want %r" % (counts, want_counts))

empty = preview.preview_counts(small_frame(), model.Plan("e", []))
if empty != {"hold": 0, "retension": 0, "swap": 0, "mount": 0}:
    fail("correctness", "empty plan counts mismatch: %r" % (empty,))


# ---------------------------------------------------------------------- workload

N = 300

big = model.Frame(name="BIG", strands=[])
for i in range(N):
    big.strands.append(
        model.Strand(
            handle="W-%04d" % i,
            position=i + 1,
            tension=30 + (i % 17),
            picks=(model.Pick(0, "A"), model.Pick(1, "B"), model.Pick(2, "C")),
        )
    )

big_plan = model.Plan("big", [])
for i in range(N):
    if i % 25 == 24:
        big_plan.specs.append(model.Spec("W-9%03d" % i, 50, supersedes="W-%04d" % i))
    else:
        big_plan.specs.append(model.Spec("warp/w-%04d" % i, 30 + (i % 5)))


calls = {"n": 0}
real_build = registry.build_handle_map


def counted(frame_arg):
    calls["n"] += 1
    return real_build(frame_arg)


registry.build_handle_map = counted
try:
    preview.preview_plan(big, big_plan)
finally:
    registry.build_handle_map = real_build

print("handle maps built on first use: %d (threshold: %d)" % (calls["n"], THRESHOLD))

if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
