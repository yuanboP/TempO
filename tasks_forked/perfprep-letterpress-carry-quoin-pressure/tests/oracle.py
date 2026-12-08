"""Grader for the carry-pressure feature. Run with python3 from the repo root."""

import sys

sys.path.insert(0, ".")

from formeworks import chase as chase_mod
from formeworks import imposition as imposition_mod
from formeworks import keys as keys_mod
from formeworks import lockup as lockup_mod
from formeworks.chase import Chase, Sort

N = 90
LIMIT = 6 * N


def fail(reason):
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def check_correctness():
    carry = getattr(lockup_mod, "carry_pressure", None)
    if carry is None:
        fail("correctness")

    previous = Chase(
        "forme-a",
        [
            Sort("Head Rule", "brass", pressure=0.62, wear=3),
            Sort("Body 12pt", "caslon", pressure=0.25, wear=1),
            Sort("Foot  Rule", "brass", pressure=0.48, wear=9),
        ],
    )
    revised = Chase(
        "forme-b",
        [
            Sort("head-rule", "brass", pressure=0.11, wear=7),
            Sort("Colophon", "caslon", pressure=0.50, wear=0),
            Sort("The Foot Rule", "brass", pressure=0.90, wear=2),
            Sort("Body 012pt", "caslon", pressure=0.01, wear=4),
        ],
    )
    before_prev = [(s.key, s.pressure, s.wear) for s in previous.sorts]
    before_rev = [(s.key, s.pressure, s.wear) for s in revised.sorts]

    out = carry(previous, revised)
    if not isinstance(out, list) or len(out) != 4:
        fail("correctness")
    if [s.key for s in out] != ["head-rule", "Colophon", "The Foot Rule", "Body 012pt"]:
        fail("correctness")
    if [s.body for s in out] != ["brass", "caslon", "brass", "caslon"]:
        fail("correctness")
    if [s.wear for s in out] != [7, 0, 2, 4]:
        fail("correctness")
    expected = [0.62, lockup_mod.DEFAULT_PRESSURE, 0.48, 0.25]
    for got, want in zip([s.pressure for s in out], expected):
        if abs(got - want) > 1e-9:
            fail("correctness")
    if [(s.key, s.pressure, s.wear) for s in previous.sorts] != before_prev:
        fail("correctness")
    if [(s.key, s.pressure, s.wear) for s in revised.sorts] != before_rev:
        fail("correctness")

    empty = carry(previous, Chase("forme-c", []))
    if empty != []:
        fail("correctness")
    fresh = carry(Chase("forme-d", []), revised)
    if [s.pressure for s in fresh] != [lockup_mod.DEFAULT_PRESSURE] * 4:
        fail("correctness")
    return carry


def workload():
    previous = Chase(
        "run-a",
        [
            Sort("Rule %d" % i, "brass-%d" % i, pressure=0.10 + (i % 40) / 100.0, wear=i)
            for i in range(N)
        ],
    )
    revised = Chase(
        "run-b",
        [
            Sort("rule-%d" % ((i * 7) % N), "brass-%d" % i, pressure=0.05, wear=0)
            for i in range(N - 10)
        ]
        + [Sort("Ornament %d" % i, "cut-%d" % i, pressure=0.05, wear=0) for i in range(10)],
    )
    return previous, revised


def main():
    carry = check_correctness()

    previous, revised = workload()

    calls = [0]
    real = keys_mod.fold

    def counted(raw):
        calls[0] += 1
        return real(raw)

    for module in (keys_mod, chase_mod, lockup_mod, imposition_mod):
        if getattr(module, "fold", None) is real:
            module.fold = counted
    try:
        carry(previous, revised)
    finally:
        for module in (keys_mod, chase_mod, lockup_mod, imposition_mod):
            if getattr(module, "fold", None) is counted:
                module.fold = real

    seen = calls[0]
    print("folds=%d limit=%d" % (seen, LIMIT))
    if seen <= LIMIT:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
