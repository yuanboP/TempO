"""Grader for the end_grip feature.

Run with python3 from the repository root.
"""

import os
import subprocess
import sys

THRESHOLD = 3
ROOT = os.getcwd()
sys.path.insert(0, ROOT)


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def expected(draft, end):
    states = [draft.threading[end] in draft.lifted(pick) for pick in range(draft.picks)]
    total = len(states)
    up = sum(1 for state in states if state)
    if up == 0:
        runs = []
    elif up == total:
        runs = [total]
    else:
        begin = next(i for i in range(total) if states[i] and not states[i - 1])
        runs = []
        length = 0
        for step in range(total):
            if states[(begin + step) % total]:
                length += 1
            elif length:
                runs.append(length)
                length = 0
        if length:
            runs.append(length)
    return {
        "end": end,
        "shaft": draft.threading[end],
        "up": up,
        "longest_float": max(runs) if runs else 0,
        "changes": 0 if up in (0, total) else 2 * len(runs),
    }


# ---------------------------------------------------------------- functional

try:
    from loomworks import coverage, drafts, library
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

grip = getattr(coverage, "end_grip", None)
if not callable(grip):
    fail("correctness", "loomworks.coverage.end_grip is missing")

cases = [
    library.plain_weave(ends=8, picks=8),
    library.twill_2_2(ends=12, picks=8),
    library.herringbone(ends=12, picks=8),
    library.satin_5(ends=10, picks=10),
    # one end pinned up on every pick, one pinned down on every pick, and one
    # whose float runs past the last pick into the first
    drafts.build(
        "awkward",
        [0, 1, 2, 3],
        [[0, 2], [0, 3], [0, 2, 3]],
        [0, 1, 2, 1, 0],
    ),
]

for draft in cases:
    for end in range(draft.ends):
        want = expected(draft, end)
        try:
            got = grip(draft, end)
        except Exception as exc:  # noqa: BLE001
            fail("correctness", "end_grip(%s, %d) raised %r" % (draft.name, end, exc))
        if not isinstance(got, dict):
            fail("correctness", "end_grip returned %r" % (got,))
        if got != want:
            fail(
                "correctness",
                "end_grip(%s, %d)\n  want %r\n  got  %r" % (draft.name, end, want, got),
            )

for draft, bad in ((cases[0], 8), (cases[0], -1), (cases[1], 99)):
    try:
        grip(draft, bad)
    except drafts.DraftError:
        pass
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "end_grip(.., %d) raised %r, wanted DraftError" % (bad, exc))
    else:
        fail("correctness", "end_grip(.., %d) did not raise DraftError" % bad)

from loomworks import inspection

report = inspection.float_report(cases[1])
longest = max(grip(cases[1], e)["longest_float"] for e in range(cases[1].ends))
if longest != report["longest_warp_float"]:
    fail(
        "correctness",
        "longest float %d disagrees with float_report %d"
        % (longest, report["longest_warp_float"]),
    )

# ---------------------------------------------------------------- measurement

PROBE = r'''
import sys
sys.path.insert(0, %r)
from loomworks import frames, library

tally = [0]
built = frames.build_frame


def counting(draft):
    tally[0] += 1
    return built(draft)


frames.build_frame = counting

from loomworks import coverage

draft = library.twill_2_2(ends=48, picks=32)
for end in range(draft.ends):
    coverage.end_grip(draft, end)
print(tally[0])
''' % (ROOT,)

probe = subprocess.run(
    [sys.executable, "-c", PROBE], capture_output=True, text=True, cwd=ROOT
)
if probe.returncode != 0:
    fail("correctness", "workload failed:\n%s" % probe.stderr.strip())

try:
    builds = int(probe.stdout.strip().splitlines()[-1])
except Exception:  # noqa: BLE001
    fail("correctness", "workload printed %r" % probe.stdout)

print("frames built over 48 end_grip calls: %d (threshold <= %d)" % (builds, THRESHOLD))
if builds <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
