"""Worklists: ordered requests handed to the bench by the front desk."""

from dataclasses import dataclass

from .bench import measure_sample
from .samples import as_sample


class WorklistError(ValueError):
    """Raised when a worklist row cannot be turned into a sample."""


@dataclass(frozen=True)
class WorklistStats:
    """Shape of a worklist before anything is read."""

    rows: int
    entries: int
    matrices: tuple


def parse_worklist(rows):
    """Normalise worklist rows into samples, in worklist order.

    Rows repeating a sample id keep the first occurrence only.
    """
    seen = set()
    entries = []
    for position, row in enumerate(rows):
        try:
            sample = as_sample(row)
        except (KeyError, TypeError, ValueError) as exc:
            raise WorklistError("row %d is not a sample: %s" % (position, exc))
        if not sample.sample_id:
            raise WorklistError("row %d has a blank sample id" % (position,))
        if sample.sample_id in seen:
            continue
        seen.add(sample.sample_id)
        entries.append(sample)
    return tuple(entries)


def worklist_stats(rows):
    """Describe a worklist without reading any of it."""
    rows = list(rows)
    entries = parse_worklist(rows)
    matrices = tuple(sorted({entry.matrix for entry in entries}))
    return WorklistStats(len(rows), len(entries), matrices)


def spot_check(rows, profile):
    """Read the leading entry of a worklist, or ``None`` if it is empty."""
    entries = parse_worklist(rows)
    if not entries:
        return None
    return measure_sample(entries[0], profile)
