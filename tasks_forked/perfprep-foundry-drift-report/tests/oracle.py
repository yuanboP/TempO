"""Grades a drift_report implementation for correctness, then for reuse."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 8


GRADE_BASES = {
    "duplex-2205": {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2},
    "austenitic-316l": {"Cr": 17.4, "Ni": 12.0, "Mo": 2.5, "C": 0.020, "Si": 0.50, "N": 0.05},
    "martensitic-410": {"Cr": 12.5, "C": 0.11, "Ni": 0.40, "Mn": 0.70, "Cu": 0.20},
}
GRADE_ORDER = ("duplex-2205", "austenitic-316l", "martensitic-410")
DRIFT_KEYS = {
    "duplex-2205": "Mo",
    "austenitic-316l": "Ni",
    "martensitic-410": "Cr",
}


def build_workload(size=120):
    from meltworks.assay import Heat

    entries = []
    for index in range(size):
        grade = GRADE_ORDER[index % len(GRADE_ORDER)]
        assay = dict(GRADE_BASES[grade])
        key = DRIFT_KEYS[grade]
        assay[key] = assay[key] * (1.0 - 0.004 * (index % 37))
        assay["Pb"] = 0.001 * (index % 5)
        if index % 11 == 0:
            assay["C"] = assay["C"] * 3.0
        entries.append((grade, Heat("H-%04d" % index, assay)))
    return entries


def expected_shape(entries, spot_check):
    verdicts = [spot_check(grade, heat) for grade, heat in entries]
    by_grade = {}
    flagged = []
    for (grade, _heat), verdict in zip(entries, verdicts):
        tally = by_grade.setdefault(grade, {"accept": 0, "rework": 0, "reject": 0})
        tally[verdict.status] += 1
        if verdict.status != "accept":
            flagged.append(verdict.heat_id)
    return {"verdicts": verdicts, "by_grade": by_grade, "flagged": flagged}


def fail_correctness(reason):
    print("reason: %s" % reason)
    print("FAIL(correctness)")
    sys.exit(0)


def main():
    try:
        from meltworks import compiler, reports
        from meltworks.grading import spot_check
    except Exception as exc:
        fail_correctness("import failed: %r" % (exc,))

    drift_report = getattr(reports, "drift_report", None)
    if not callable(drift_report):
        fail_correctness("meltworks.reports.drift_report is missing")

    try:
        entries = build_workload()
        expected = expected_shape(entries, spot_check)
    except Exception as exc:
        fail_correctness("workload setup failed: %r" % (exc,))

    calls = [0]
    original = compiler.compile_recipe

    def counting_compile(recipe):
        calls[0] += 1
        return original(recipe)

    compiler.compile_recipe = counting_compile
    try:
        observed_error = None
        try:
            produced = drift_report(entries)
        except Exception as exc:
            produced = None
            observed_error = exc
        count = calls[0]
    finally:
        compiler.compile_recipe = original

    if observed_error is not None:
        fail_correctness("drift_report raised %r" % (observed_error,))

    if not isinstance(produced, dict):
        fail_correctness("expected a dict, got %r" % (type(produced).__name__,))
    for key in ("verdicts", "by_grade", "flagged"):
        if key not in produced:
            fail_correctness("missing key %r" % (key,))
    if list(produced["verdicts"]) != expected["verdicts"]:
        fail_correctness("verdicts do not match a per-heat spot check")
    if produced["by_grade"] != expected["by_grade"]:
        fail_correctness("by_grade %r != %r" % (produced["by_grade"], expected["by_grade"]))
    if list(produced["flagged"]) != expected["flagged"]:
        fail_correctness("flagged list does not match")

    empty = drift_report([])
    if list(empty["verdicts"]) or empty["by_grade"] or list(empty["flagged"]):
        fail_correctness("empty entries must give empty results")

    single = entries[:1]
    one = drift_report(single)
    if list(one["verdicts"]) != [spot_check(single[0][0], single[0][1])]:
        fail_correctness("single entry does not match a spot check")
    if set(one["by_grade"]) != {single[0][0]}:
        fail_correctness("by_grade must only hold grades present in entries")

    repeated = [entries[0], entries[0], entries[3]]
    rep = drift_report(repeated)
    if len(rep["verdicts"]) != 3:
        fail_correctness("repeated entries must each produce a verdict")

    print("recipe compiles on first report: %d" % count)
    print("threshold: <= %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
