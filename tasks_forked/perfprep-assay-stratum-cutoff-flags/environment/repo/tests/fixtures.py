"""Shared fixtures for the test suite."""

from coreflow import Sample, SampleSet, StratumChart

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


def chart():
    return StratumChart(BOUNDARIES, LABELS)


def sample(sample_id, depth, grade=1.0, recovery=0.95, hole="DDH001"):
    return Sample(sample_id, hole, depth, grade, recovery)


def small_set():
    rows = [
        sample("S1", 30.0, grade=0.4, recovery=0.90),
        sample("S2", 5.0, grade=1.2, recovery=0.99),
        sample("S3", 62.0, grade=3.1, recovery=0.72),
        sample("S4", 27.5, grade=0.9, recovery=0.95),
        sample("S5", 130.0, grade=0.1, recovery=0.88, hole="DDH002"),
        sample("S6", 13.0, grade=2.0, recovery=0.61, hole="DDH002"),
    ]
    return SampleSet(chart(), rows)
