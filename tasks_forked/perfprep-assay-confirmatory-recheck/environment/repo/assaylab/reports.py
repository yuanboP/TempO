"""Reports assembled over a graded run."""

from . import curves
from . import grading
from . import matrix

BAND_ORDER = ("low", "normal", "high", "unbanded")


def run_summary(samples, bench_id):
    """Per-analyte band counts across a run."""
    counts = {}
    for graded in grading.grade_run(samples, bench_id):
        for analyte, band in graded["bands"].items():
            counts.setdefault(analyte, dict.fromkeys(BAND_ORDER, 0))
            counts[analyte][band] += 1
    return {analyte: dict(rows) for analyte, rows in sorted(counts.items())}


def band_rollup(samples, bench_id):
    """Sample ids grouped by the bands they landed in."""
    rollup = dict((band, []) for band in BAND_ORDER)
    for graded in grading.grade_run(samples, bench_id):
        for band in sorted(set(graded["bands"].values())):
            rollup[band].append(graded["sample_id"])
    return rollup


def recovery_audit(samples, bench_id):
    """Recovery of each sample once its matrix handling has been applied."""
    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        graded = grading.grade_with(sample, compiled, factor)
        target = matrix.recovery_target(sample["matrix"])
        total = sum(graded["values"].values())
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "matrix": sample["matrix"],
                "recovery": round(total * target, 6),
                "off_band": grading.off_band(graded),
            }
        )
    return rows


def worklist(samples, bench_id):
    """Samples that need a bench review, in run order."""
    return [
        graded["sample_id"]
        for graded in grading.grade_run(samples, bench_id)
        if grading.off_band(graded)
    ]
