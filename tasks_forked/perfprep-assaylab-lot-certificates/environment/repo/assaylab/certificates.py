"""Certificate rows, flags and the roll-up that goes on the cover sheet."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    method: str
    value: float
    flag: str


@dataclass(frozen=True)
class LotCertificate:
    rows: tuple
    summary: dict
    passed: bool


def classify(value, limits):
    """Return "low", "high" or "in" for `value` against `limits`."""
    if value < limits.low:
        return "low"
    if value > limits.high:
        return "high"
    return "in"


def build_row(sample, reading, config):
    """Turn one reading into the row that appears on a certificate."""
    value = round(reading.value, 4)
    return CertificateRow(
        sample_id=sample.sample_id,
        method=sample.method,
        value=value,
        flag=classify(value, config.limits_for(sample.method)),
    )


def summarize(rows):
    """Roll certificate rows up per method."""
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row.method, {"count": 0, "flagged": 0})
        bucket["count"] += 1
        if row.flag != "in":
            bucket["flagged"] += 1
    return summary
