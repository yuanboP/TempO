"""Grade a candidate implementation of assaykit.worklist.run_worklist."""

import sys

sys.path.insert(0, ".")

import assaykit
from assaykit import calibration, worklist
from assaykit.bench import Bench

PROFILE = "serum-basic"
ALT_PROFILE = "urine-basic"
THRESHOLD = 4
WORKLOAD = 40

GATE_ROWS = [
    {"sample_id": "G1", "signal": 0.42},
    {"sample_id": "G2", "signal": 3.10, "matrix": "urine"},
    {"sample_id": "G2", "signal": 9.99},
    {"sample_id": "G3", "signal": 0.00},
    {"sample_id": "G4", "signal": 45.0},
    {"sample_id": "G5", "signal": 9000.0},
    {"sample_id": "G6", "signal": 12.5},
]

BIG_ROWS = [
    {"sample_id": "L%02d" % index, "signal": round(0.3 + index * 1.15, 3)}
    for index in range(WORKLOAD)
]


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(" + kind + ")")
    raise SystemExit(1)


def expected_report(rows, profile):
    entries = worklist.parse_worklist(rows)
    with Bench.open(profile) as bench:
        readings = tuple(bench.measure(entry) for entry in entries)
    clean = [r for r in readings if r.flag == "ok"]
    flagged = tuple(sorted(r.sample_id for r in readings if r.flag != "ok"))
    if clean:
        mean = round(sum(r.concentration for r in clean) / len(clean), 4)
    else:
        mean = 0.0
    return readings, flagged, mean


def check(rows, profile):
    readings, flagged, mean = expected_report(rows, profile)
    try:
        report = worklist.run_worklist(rows, profile)
    except Exception as exc:
        fail("correctness", "run_worklist raised %r" % (exc,))
    for attr in ("profile", "readings", "flagged", "mean_concentration"):
        if not hasattr(report, attr):
            fail("correctness", "report is missing attribute %r" % (attr,))
    if report.profile != profile:
        fail("correctness", "profile is %r, expected %r" % (report.profile, profile))
    if tuple(report.readings) != readings:
        fail(
            "correctness",
            "readings are %r, expected %r" % (tuple(report.readings), readings),
        )
    if tuple(report.flagged) != flagged:
        fail(
            "correctness",
            "flagged is %r, expected %r" % (tuple(report.flagged), flagged),
        )
    if abs(float(report.mean_concentration) - mean) > 1e-9:
        fail(
            "correctness",
            "mean_concentration is %r, expected %r"
            % (report.mean_concentration, mean),
        )
    return report


def functional_gate():
    if not hasattr(worklist, "run_worklist"):
        fail("correctness", "assaykit.worklist has no run_worklist")
    if not hasattr(worklist, "WorklistReport"):
        fail("correctness", "assaykit.worklist has no WorklistReport")
    if not hasattr(assaykit, "run_worklist") or not hasattr(
        assaykit, "WorklistReport"
    ):
        fail("correctness", "run_worklist / WorklistReport are not exported")

    fields = getattr(worklist.WorklistReport, "__dataclass_fields__", None)
    if fields is None:
        fail("correctness", "WorklistReport is not a dataclass")
    if tuple(fields) != ("profile", "readings", "flagged", "mean_concentration"):
        fail("correctness", "WorklistReport fields are %r" % (tuple(fields),))

    report = check(GATE_ROWS, PROFILE)
    if not isinstance(report, worklist.WorklistReport):
        fail("correctness", "run_worklist did not return a WorklistReport")
    try:
        hash(report)
    except TypeError:
        fail("correctness", "WorklistReport is not frozen")

    check(GATE_ROWS, ALT_PROFILE)

    empty = worklist.run_worklist([], PROFILE)
    if tuple(empty.readings) or tuple(empty.flagged):
        fail("correctness", "empty worklist produced readings or flags")
    if float(empty.mean_concentration) != 0.0:
        fail("correctness", "empty worklist mean is %r" % (empty.mean_concentration,))

    try:
        worklist.run_worklist([{"sample_id": "  ", "signal": 1.0}], PROFILE)
    except worklist.WorklistError:
        pass
    except Exception as exc:
        fail("correctness", "blank sample id raised %r, expected WorklistError" % (exc,))
    else:
        fail("correctness", "blank sample id was accepted")

    try:
        worklist.run_worklist([{"sample_id": "X1"}], PROFILE)
    except worklist.WorklistError:
        pass
    except Exception as exc:
        fail("correctness", "missing signal raised %r, expected WorklistError" % (exc,))
    else:
        fail("correctness", "missing signal was accepted")


def main():
    functional_gate()

    seen = []
    original = calibration.build_calibration

    def counting(profile, *args, **kwargs):
        seen.append(profile)
        return original(profile, *args, **kwargs)

    calibration.build_calibration = counting
    try:
        worklist.run_worklist(BIG_ROWS, PROFILE)
    except Exception as exc:
        calibration.build_calibration = original
        fail("correctness", "run_worklist raised on the workload: %r" % (exc,))
    finally:
        calibration.build_calibration = original

    count = len(seen)
    print("workload: %d worklist entries, 1 profile" % WORKLOAD)
    print("curve builds observed: %d" % count)
    print("threshold: <= %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")
        raise SystemExit(1)


main()
