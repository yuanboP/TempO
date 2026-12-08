
"""Grade a solution to the flag_below_cutoff feature.

Run with `python3 oracle.py` from the repository root.
"""

import sys

sys.path.insert(0, ".")

import coreflow.chart as chart_mod
from coreflow import Sample, SampleSet, StratumChart
from coreflow import screening

BOUNDARIES = [0.0, 12.0, 25.0, 41.0, 58.0, 76.0, 95.0, 120.0]
LABELS = [
    "overburden",
    "saprolite",
    "oxide",
    "transition",
    "sulphide",
    "shear",
    "footwall",
    "basement",
]
CUTOFFS = {
    "overburden": 0.5,
    "saprolite": 0.8,
    "oxide": 1.2,
    "transition": 1.5,
    "sulphide": 2.0,
    "footwall": 1.1,
    "basement": 0.4,
}

WORKLOAD_ROWS = 400
THRESHOLD = 40


def chart():
    return StratumChart(BOUNDARIES, LABELS)


def make_samples(count):
    rows = []
    state = 20240917
    for i in range(count):
        state = (1103515245 * state + 12345) % (1 << 31)
        depth = (state % 1400000) / 10000.0
        state = (1103515245 * state + 12345) % (1 << 31)
        grade = (state % 40000) / 10000.0
        state = (1103515245 * state + 12345) % (1 << 31)
        recovery = 0.6 + (state % 4000) / 10000.0
        rows.append(
            Sample("S%04d" % i, "DDH%03d" % (i % 7), depth, grade, recovery)
        )
    return rows


def expected(samples, cutoffs):
    reference = chart()
    out = []
    for sample in samples:
        stratum = reference.resolve(sample.depth)
        if stratum in cutoffs and sample.grade < cutoffs[stratum]:
            out.append(
                (
                    sample.sample_id,
                    stratum,
                    sample.grade,
                    round(cutoffs[stratum] - sample.grade, 6),
                )
            )
    return out


def as_tuples(findings):
    return [
        (f.sample_id, f.stratum, f.grade, round(f.shortfall, 6)) for f in findings
    ]


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    flag = getattr(screening, "flag_below_cutoff", None)
    if flag is None:
        fail("correctness", "screening.flag_below_cutoff is missing")

    # ---- functional gate, uninstrumented -------------------------------
    hand = [
        Sample("A1", "DDH001", 30.0, 0.4, 0.9),
        Sample("A2", "DDH001", 5.0, 1.2, 0.99),
        Sample("A3", "DDH001", 62.0, 3.1, 0.72),
        Sample("A4", "DDH001", 27.5, 0.9, 0.95),
        Sample("A5", "DDH002", 130.0, 0.1, 0.88),
        Sample("A6", "DDH002", 13.0, 2.0, 0.61),
        Sample("A7", "DDH002", 45.0, 9.9, 0.93),
        Sample("A8", "DDH002", 80.0, 0.0, 0.93),
    ]
    checks = [
        (hand, CUTOFFS),
        (hand, {}),
        (hand, {"oxide": 1.2}),
        (hand, {"shear": 5.0}),
        ([], CUTOFFS),
        (make_samples(WORKLOAD_ROWS), CUTOFFS),
    ]
    for rows, cutoffs in checks:
        got = as_tuples(flag(SampleSet(chart(), rows), cutoffs))
        want = expected(rows, cutoffs)
        if got != want:
            fail(
                "correctness",
                "wrong findings for %d samples / %d cutoffs:\n  got  %r\n  want %r"
                % (len(rows), len(cutoffs), got[:6], want[:6]),
            )

    # ---- instrument from outside the package ---------------------------
    calls = {"n": 0}
    original = chart_mod.StratumChart.resolve

    def counted(self, depth):
        calls["n"] += 1
        return original(self, depth)

    chart_mod.StratumChart.resolve = counted
    try:
        workload = SampleSet(chart(), make_samples(WORKLOAD_ROWS))
        flag(workload, CUTOFFS)
    finally:
        chart_mod.StratumChart.resolve = original

    observed = calls["n"]
    print("rows in workload: %d" % WORKLOAD_ROWS)
    print("single-depth chart resolutions on first use: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed > THRESHOLD:
        print("FAIL(regressed)")
        sys.exit(1)
    print("PASS(efficient)")


main()
