"""Grader for the `inspection_drift` feature."""

import os
import subprocess
import sys

THRESHOLD = 6
PREVIOUS_N = 300
INCOMING_N = 300

# The repository root, not this file's directory. test.sh runs the oracle from
# /app with PYTHONPATH=/app while the oracle itself lives in /tests, so
# dirname(__file__) pointed `unittest discover -t .` at the wrong tree.
ROOT = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


# ---------------------------------------------------------------- child modes

def _workload():
    from apiary.frames import Frame

    combs = ("foundation", "drawn", "brood", "honey")
    previous = [
        Frame("T%04d" % i, i, combs[i % 4], 100 * (i % 40))
        for i in range(PREVIOUS_N)
    ]
    incoming = [
        Frame("T%04d" % i, (i * 7) % INCOMING_N, combs[(i + 1) % 4], 50 * (i % 30))
        for i in range(INCOMING_N)
    ]
    return previous, incoming


def run_gate():
    from apiary.frames import Frame
    from apiary.reconcile import inspection_drift

    previous = [
        Frame("A1", 0, "brood", 2100),
        Frame("A2", 1, "drawn", 800),
        Frame("A3", 2, "honey", 3400),
        Frame("A4", 3, "foundation", 300),
    ]
    incoming = [
        Frame("A1", 0, "brood", 2400),
        Frame("A3", 1, "honey", 3600),
        Frame("A2", 2, "honey", 2900),
        Frame("B7", 3, "foundation", 320),
    ]

    got = [tuple(e) for e in inspection_drift(previous, incoming)]
    want = [
        ("A1", 0, 0, False),
        ("A3", 2, 1, False),
        ("A2", 1, 2, True),
        ("B7", None, 3, False),
    ]
    assert got == want, "drift mismatch: %r" % (got,)

    assert inspection_drift(previous, []) == []
    assert [tuple(e) for e in inspection_drift([], incoming)] == [
        ("A1", None, 0, False),
        ("A3", None, 1, False),
        ("A2", None, 2, False),
        ("B7", None, 3, False),
    ]

    # order follows `incoming` as written, not slot order
    shuffled = [incoming[3], incoming[0], incoming[2]]
    assert [e.tag for e in inspection_drift(previous, shuffled)] == ["B7", "A1", "A2"]

    # a tag listed twice on the previous sheet resolves to its lowest slot
    dupes = [Frame("D1", 5, "honey", 10), Frame("D1", 2, "brood", 20)]
    entry = inspection_drift(dupes, [Frame("D1", 9, "brood", 30)])[0]
    assert tuple(entry) == ("D1", 2, 9, False), "duplicate tag: %r" % (tuple(entry),)

    # entries must be usable by the existing renderer
    from apiary.report import render_drift

    assert render_drift(inspection_drift(previous, incoming)) == [
        "A1 held 0",
        "A3 2 -> 1",
        "A2 1 -> 2 (comb)",
        "B7 new at 3",
    ]
    print("gate ok")


def run_measure():
    import apiary.slots as slots
    from apiary.reconcile import inspection_drift

    previous, incoming = _workload()

    calls = [0]
    original = slots.build_tag_index

    def counted(frames):
        calls[0] += 1
        return original(frames)

    slots.build_tag_index = counted
    try:
        entries = inspection_drift(previous, incoming)
    finally:
        slots.build_tag_index = original

    assert len(entries) == INCOMING_N, "workload returned %d entries" % len(entries)
    print("COUNT %d" % calls[0])


# --------------------------------------------------------------------- driver

def child(mode):
    return subprocess.run(
        [sys.executable, os.path.abspath(__file__), mode],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def main():
    if len(sys.argv) > 1:
        sys.path.insert(0, ROOT)
        {"--gate": run_gate, "--measure": run_measure}[sys.argv[1]]()
        return

    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        fail("correctness", "existing tests failed:\n" + tests.stdout + tests.stderr)

    gate = child("--gate")
    if gate.returncode != 0:
        fail("correctness", "feature gate failed:\n" + gate.stdout + gate.stderr)

    measured = child("--measure")
    if measured.returncode != 0:
        fail("correctness", "workload failed:\n" + measured.stdout + measured.stderr)

    count = None
    for line in measured.stdout.splitlines():
        if line.startswith("COUNT "):
            count = int(line.split()[1])
    if count is None:
        fail("correctness", "no count observed:\n" + measured.stdout + measured.stderr)

    print("tag index builds: %d (threshold <= %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
