"""Ad-hoc lookups used by the logging console."""

from . import screening


def stratum_of_depth(sample_set, depth):
    """Which stratum a logger's typed-in depth falls in."""
    return sample_set.stratum_at(depth)


def describe_depth(sample_set, depth):
    stratum = sample_set.stratum_at(depth)
    means = screening.mean_grade_by_stratum(sample_set)
    return "%s (mean grade %.3f)" % (stratum, means.get(stratum, float("nan")))


def samples_in_stratum(sample_set, label):
    rows = sample_set.rows_by_stratum().get(label, [])
    return [sample_set.samples[row] for row in rows]
