"""Small helpers for one-off work from the console."""

from .bench import Bench


def measure_one(sample):
    """Take a single reading for one sample."""
    with Bench() as bench:
        return bench.measure(sample)


def describe_sample(sample):
    reading = measure_one(sample)
    return "%s/%s -> %.3f" % (reading.code, reading.family, reading.value)
