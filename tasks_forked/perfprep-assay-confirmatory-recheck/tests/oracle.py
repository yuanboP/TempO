"""Oracle for assay-confirmatory-recheck.

Run with python3 from the repository root.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 2
MATRICES = ("serum", "urine", "saline", "plasma")


def workload():
    samples = []
    for index in range(24):
        samples.append(
            {
                "sample_id": "S%03d" % (index + 1),
                "matrix": MATRICES[index % len(MATRICES)],
                "readings": {
                    "alt": 40.0 + 6.0 * index,
                    "crp": 20.0 + 9.0 * index,
                    "tsh": 30.0 + 11.0 * index,
                    "k": 30.0 + 3.0 * index,
                    "unknown_marker": 12.0 + index,
                },
            }
        )
    return samples


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def expected_rows(samples, bench_id):
    from assaylab import curves, grading, matrix

    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        plain = grading.grade_with(sample, compiled)
        confirmed = grading.grade_with(sample, compiled, factor)
        shifts = []
        for analyte in sorted(plain["bands"]):
            if plain["bands"][analyte] != confirmed["bands"][analyte]:
                shifts.append(
                    {
                        "analyte": analyte,
                        "band": plain["bands"][analyte],
                        "confirm_band": confirmed["bands"][analyte],
                    }
                )
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "confirm_factor": factor,
                "shifts": shifts,
            }
        )
    return rows


COUNT_CHILD = """
import os, sys
sys.path.insert(0, os.getcwd())
import assaylab
from assaylab import reports, standards

MATRICES = ("serum", "urine", "saline", "plasma")
samples = []
for index in range(24):
    samples.append({
        "sample_id": "S%03d" % (index + 1),
        "matrix": MATRICES[index % len(MATRICES)],
        "readings": {
            "alt": 40.0 + 6.0 * index,
            "crp": 20.0 + 9.0 * index,
            "tsh": 30.0 + 11.0 * index,
            "k": 30.0 + 3.0 * index,
            "unknown_marker": 12.0 + index,
        },
    })

hits = []
original = standards.raw_points

def counted(bench_id):
    hits.append(bench_id)
    return original(bench_id)

standards.raw_points = counted
reports.recheck_report(samples, "bench-a")
standards.raw_points = original
print("COUNT=%d" % len(hits))
"""


def main():
    samples = workload()

    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        fail("correctness", "existing tests fail:\n" + tests.stdout + tests.stderr)

    try:
        from assaylab import reports
    except Exception as exc:
        fail("correctness", "cannot import assaylab.reports: %r" % (exc,))

    if not hasattr(reports, "recheck_report"):
        fail("correctness", "assaylab.reports.recheck_report is missing")

    try:
        observed = reports.recheck_report(samples, "bench-a")
    except Exception as exc:
        fail("correctness", "recheck_report raised %r" % (exc,))

    wanted = expected_rows(samples, "bench-a")

    if not isinstance(observed, list) or len(observed) != len(wanted):
        fail("correctness", "expected %d rows, got %r" % (len(wanted), observed))

    for got, want in zip(observed, wanted):
        if not isinstance(got, dict):
            fail("correctness", "row is not a dict: %r" % (got,))
        if got.get("sample_id") != want["sample_id"]:
            fail("correctness", "sample_id %r != %r" % (got.get("sample_id"), want["sample_id"]))
        if got.get("confirm_factor") != want["confirm_factor"]:
            fail(
                "correctness",
                "%s confirm_factor %r != %r"
                % (want["sample_id"], got.get("confirm_factor"), want["confirm_factor"]),
            )
        got_shifts = got.get("shifts")
        if not isinstance(got_shifts, list):
            fail("correctness", "%s shifts is not a list" % want["sample_id"])
        normalised = [
            {
                "analyte": s.get("analyte"),
                "band": s.get("band"),
                "confirm_band": s.get("confirm_band"),
            }
            for s in got_shifts
        ]
        if normalised != want["shifts"]:
            fail(
                "correctness",
                "%s shifts %r != %r" % (want["sample_id"], normalised, want["shifts"]),
            )

    if not any(row["shifts"] for row in wanted):
        fail("correctness", "workload produced no band shifts; oracle is degenerate")

    child = subprocess.run(
        [sys.executable, "-c", COUNT_CHILD], capture_output=True, text=True
    )
    if child.returncode != 0:
        fail("correctness", "instrumented run failed:\n" + child.stdout + child.stderr)

    count = None
    for line in child.stdout.splitlines():
        if line.startswith("COUNT="):
            count = int(line.split("=", 1)[1])
    if count is None:
        fail("correctness", "instrumented run produced no count:\n" + child.stdout)

    print("calibrator set loads on first report: %d" % count)
    print("threshold: %d" % THRESHOLD)

    if count <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
