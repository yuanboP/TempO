
"""Oracle for granary-settled-band.

Run from the repository root:  python3 oracle.py
Prints exactly one of PASS(efficient) / FAIL(regressed) / FAIL(correctness).
"""

import os
import subprocess
import sys

# repo root, not this file's dir: the oracle lives in /tests, the repo in /app
ROOT = (os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd())
THRESHOLD = 4
WORKLOAD_LOTS = 150


FUNCTIONAL = r"""
import sys

from granary.envelope import forget
from granary.intake import IntakeRun, IntakeLine
from granary.lots import Lot
from granary.spec import spec_from_rows

forget()

fields = [f for f in IntakeLine.__dataclass_fields__]
assert fields[:4] == ["lot_id", "mass_kg", "accepted", "note"], fields
assert fields[-1] == "band", fields

spec = spec_from_rows(
    "winter", 3,
    [("mill", 62.0, 68.0), ("feed", 50.0, 58.0), ("seed", 68.0, 74.0),
     ("tail", 40.0, 52.0)],
    floor=44.0,
)

lots = [
    Lot("A", 63.0, 11.0, 900.0),    # accepted, mill
    Lot("B", 60.0, 11.0, 900.0),    # accepted, gap -> None
    Lot("C", 51.0, 19.0, 900.0),    # damp, but still in tail
    Lot("D", 70.0, 11.0, 100.0),    # short, but still in seed
    Lot("E", 44.0, 11.0, 900.0),    # accepted, floor-clipped tail
    Lot("F", 41.0, 11.0, 900.0),    # below floor -> None
    Lot("G", 53.0, 11.0, 900.0),    # accepted, feed (overlap resolved down)
    Lot("H", 74.0, 11.0, 900.0),    # half-open upper edge -> None
]

lines = IntakeRun(spec, lots).settle()
got = [(l.lot_id, l.accepted, l.note, l.band) for l in lines]
want = [
    ("A", True, "accepted", "mill"),
    ("B", True, "accepted", None),
    ("C", False, "damp", "tail"),
    ("D", False, "short", "seed"),
    ("E", True, "accepted", "tail"),
    ("F", True, "accepted", None),
    ("G", True, "accepted", "feed"),
    ("H", True, "accepted", None),
]
if got != want:
    sys.stderr.write("settle mismatch\nwant %r\ngot  %r\n" % (want, got))
    raise SystemExit(1)

run = IntakeRun(spec, lots)
assert run.accepted_mass() == 900.0 * 6, run.accepted_mass()
assert run.rejected_notes() == ["damp", "short"], run.rejected_notes()
print("functional-ok")
"""


COUNTER = r"""
import sys

import granary.envelope as envelope_mod
from granary.intake import IntakeRun
from granary.lots import Lot
from granary.spec import spec_from_rows

envelope_mod.forget()

calls = [0]
_real_build = envelope_mod.build_envelope


def counting_build(spec):
    calls[0] += 1
    return _real_build(spec)


envelope_mod.build_envelope = counting_build

spec = spec_from_rows(
    "winter", 3,
    [("mill", 62.0, 68.0), ("feed", 50.0, 58.0), ("seed", 68.0, 74.0),
     ("tail", 40.0, 52.0)],
    floor=44.0,
)

N = %d
lots = [
    Lot("L%%04d" %% i, 44.0 + (i %% 31) + (i %% 7) * 0.25, 10.0 + (i %% 5) * 0.5,
        400.0 + (i %% 11) * 50.0)
    for i in range(N)
]

run = IntakeRun(spec, lots)
lines = run.settle()          # the workload's FIRST use
assert len(lines) == N, len(lines)
print("BUILDS=%%d" %% calls[0])
""" % WORKLOAD_LOTS


def run_python(source):
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-c", source],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )


def main():
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT, capture_output=True, text=True,
    )
    if tests.returncode != 0:
        sys.stdout.write(tests.stdout)
        sys.stderr.write(tests.stderr)
        print("existing test suite failed")
        print("FAIL(correctness)")
        return 1

    functional = run_python(FUNCTIONAL)
    if functional.returncode != 0 or "functional-ok" not in functional.stdout:
        sys.stdout.write(functional.stdout)
        sys.stderr.write(functional.stderr)
        print("FAIL(correctness)")
        return 1

    counted = run_python(COUNTER)
    if counted.returncode != 0:
        sys.stdout.write(counted.stdout)
        sys.stderr.write(counted.stderr)
        print("FAIL(correctness)")
        return 1

    builds = None
    for line in counted.stdout.splitlines():
        if line.startswith("BUILDS="):
            builds = int(line.split("=", 1)[1])
    if builds is None:
        print("instrumentation produced no count")
        print("FAIL(correctness)")
        return 1

    print("workload lots: %d" % WORKLOAD_LOTS)
    print("build_envelope calls on first settle(): %d" % builds)
    print("threshold: <= %d" % THRESHOLD)
    if builds <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
