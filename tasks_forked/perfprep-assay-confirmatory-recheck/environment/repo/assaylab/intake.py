"""Single sample intake checks."""

from . import grading


def bench_check(sample, bench_id):
    """Check one sample as it arrives at a bench."""
    graded = grading.grade_sample(sample, bench_id)
    return {
        "sample_id": sample["sample_id"],
        "matrix": sample["matrix"],
        "flagged": grading.off_band(graded),
    }


def accept(sample):
    """Whether a sample carries enough detail to be graded."""
    return bool(sample.get("sample_id")) and bool(sample.get("readings"))
