from __future__ import annotations

from typing import Iterable, List, Optional

from belfry.types import Bell


def consult_bell(tower, mark: str) -> Optional[Bell]:
    """Return the parish record for ``mark``, or None if the vestry has no such bell."""
    return tower.parish.fetch_bell(mark)


def load_bells(tower, marks: Iterable[str]) -> List[Optional[Bell]]:
    """Load parish records for each mark, preserving order. Missing marks yield None."""
    return [consult_bell(tower, mark) for mark in marks]


def consult_note(tower, mark: str) -> Optional[str]:
    bell = consult_bell(tower, mark)
    return None if bell is None else bell.note
