"""Accepted samples and the shapes they arrive in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """One accepted sample waiting for a slot."""

    sample_id: str
    instrument: str
    matrix: str
    priority: int = 0


def parse_samples(rows):
    """Read samples out of ``id,instrument,matrix,priority`` rows."""
    parsed = []
    for row in rows:
        if isinstance(row, Sample):
            parsed.append(row)
            continue
        if isinstance(row, dict):
            parsed.append(
                Sample(
                    sample_id=row["sample_id"],
                    instrument=row["instrument"],
                    matrix=row.get("matrix", "aqueous"),
                    priority=int(row.get("priority", 0)),
                )
            )
            continue
        parts = [part.strip() for part in str(row).split(",")]
        if len(parts) < 3:
            raise ValueError("sample row needs at least id, instrument, matrix")
        priority = int(parts[3]) if len(parts) > 3 and parts[3] else 0
        parsed.append(Sample(parts[0], parts[1], parts[2], priority))
    return parsed


def by_matrix(samples, matrix):
    return [sample for sample in samples if sample.matrix == matrix]
