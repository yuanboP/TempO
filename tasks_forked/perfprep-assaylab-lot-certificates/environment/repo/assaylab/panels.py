"""Panels: the routines the lab runs against a bench it already holds."""

from .samples import group_by_method


def run_panel(bench, samples):
    """Read every sample in a panel and return the readings in order."""
    return [bench.run(sample) for sample in samples]


def replicate_study(bench, sample, repeats):
    """Read one sample `repeats` times and return the spread of the readings."""
    values = [bench.run(sample).value for _ in range(repeats)]
    return {
        "sample_id": sample.sample_id,
        "method": sample.method,
        "min": min(values),
        "max": max(values),
        "mean": round(sum(values) / len(values), 6),
    }


def screen_series(bench, samples):
    """Return the readings that fall outside their method's window."""
    flagged = []
    for sample in samples:
        reading = bench.run(sample)
        if not bench.config.limits_for(sample.method).contains(reading.value):
            flagged.append(reading)
    return flagged


def method_coverage(bench, samples):
    """Report how many samples each method in the run accounts for."""
    buckets = group_by_method(samples)
    return {method: len(members) for method, members in sorted(buckets.items())}
