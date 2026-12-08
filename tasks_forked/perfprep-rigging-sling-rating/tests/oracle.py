"""Grader for the "sling rated for the whole leg" feature.

Correctness is checked first; only then is the planner's bottom-up load
accumulation counted for a single planning run.
"""

import os
import subprocess
import sys

# repo root, not this file's dir: the oracle lives in /tests, the repo in /app
ROOT = (os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd())
SWEEP_BUDGET = 3


def fail(kind, why):
    print("reason: %s" % why)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def run_package_tests():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([ROOT, os.path.join(ROOT, "tests")])
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q", "-s", "tests", "-t", "tests"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("correctness", "package tests failed\n" + proc.stdout + proc.stderr)


sys.path.insert(0, ROOT)
run_package_tests()

from riggingplan import Bar, Pick, plan, walk, yard_stock  # noqa: E402
from riggingplan.hardware import DESIGN_FACTOR  # noqa: E402
import riggingplan.loads as loads  # noqa: E402


def build_rig(fanout, levels, tag="0"):
    """Independent rig builder, so the grader owns its own workload."""

    def build(prefix, level):
        if level == levels:
            return Pick("P" + prefix, 60.0 + 10.0 * (len(prefix) % 5))
        legs = [build(prefix + str(i), level + 1) for i in range(fanout)]
        return Bar("B" + prefix, 35.0, legs)

    return build(tag, 0)


def suspended(node):
    """Total load at *node*, computed without touching the package."""
    legs = getattr(node, "legs", None)
    if legs is None:
        return node.mass_kg
    return node.tare_kg + sum(suspended(leg) for leg in legs)


def check(rig):
    stock = yard_stock()
    result = plan(rig, stock)
    points = list(walk(rig))

    if len(result) != len(points):
        fail("correctness", "expected %d entries, got %d" % (len(points), len(result)))
    if [e.tag for e in result.entries] != [n.tag for n in points]:
        fail("correctness", "entries are no longer in walk order")

    for entry, node in zip(result.entries, points):
        total = suspended(node)
        if abs(entry.load_kg - total) > 1e-6:
            fail(
                "correctness",
                "%s: load_kg %.3f, expected %.3f" % (entry.tag, entry.load_kg, total),
            )
        want = stock.smallest_rated_for(total * DESIGN_FACTOR).code
        if entry.sling_code != want:
            fail(
                "correctness",
                "%s: sling %s rated for %.1f kg only, whole leg is %.1f kg (want %s)"
                % (entry.tag, entry.sling_code, suspended_own(node), total, want),
            )


def suspended_own(node):
    legs = getattr(node, "legs", None)
    return node.tare_kg if legs is not None else node.mass_kg


# --- functional gate -------------------------------------------------------
check(build_rig(2, 2))
check(build_rig(3, 3))
check(Pick("solo", 480.0))
check(Bar("pair", 50.0, [Pick("a", 900.0), Pick("b", 120.0)]))

# --- cost gate -------------------------------------------------------------
original = loads._sweep
sweeps = []


def counting(root):
    sweeps.append(root)
    return original(root)


loads._sweep = counting
try:
    workload = build_rig(3, 3)          # 40 points
    plan(workload, yard_stock())        # first use of the workload
finally:
    loads._sweep = original

print("points planned: %d" % len(list(walk(workload))))
print("load accumulations: %d (budget %d)" % (len(sweeps), SWEEP_BUDGET))

if len(sweeps) > SWEEP_BUDGET:
    print("FAIL(regressed)")
    raise SystemExit(1)

print("PASS(efficient)")
