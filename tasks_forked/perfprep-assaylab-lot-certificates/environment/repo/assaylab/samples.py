"""Sample records as they arrive from the receiving desk."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    sample_id: str
    method: str
    raw: float
    dilution: float = 1.0

    def label(self):
        return "{0}/{1}".format(self.method, self.sample_id)


def group_by_method(samples):
    """Bucket samples by the method they were booked in under."""
    buckets = {}
    for sample in samples:
        buckets.setdefault(sample.method, []).append(sample)
    return buckets
