"""Sample records as they arrive from the tube reader."""

from dataclasses import dataclass

DEFAULT_MATRIX = "serum"


@dataclass(frozen=True)
class Sample:
    """One tube presented to the bench."""

    sample_id: str
    signal: float
    matrix: str = DEFAULT_MATRIX


def as_sample(record):
    """Coerce a mapping (or an existing :class:`Sample`) into a sample."""
    if isinstance(record, Sample):
        return record
    sample_id = str(record["sample_id"]).strip()
    signal = float(record["signal"])
    matrix = str(record.get("matrix", DEFAULT_MATRIX)).strip() or DEFAULT_MATRIX
    return Sample(sample_id, signal, matrix)
