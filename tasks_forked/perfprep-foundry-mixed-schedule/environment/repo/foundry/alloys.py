"""The alloy book.

Every grade the floor is certified to pour, with the numbers the melt deck
needs: liquidus, the standard charge weight of the crucible, and the linear
shrink allowance the pattern shop already compensated for.
"""

from dataclasses import dataclass


class UnknownGrade(KeyError):
    """Raised when a ticket names a grade that is not in the book."""


@dataclass(frozen=True)
class AlloySpec:
    grade: str
    liquidus_c: int
    charge_kg: float
    shrink_pct: float
    skim_passes: int


_BOOK = {
    "GX40": AlloySpec("GX40", 1465, 180.0, 2.10, 3),
    "CF8M": AlloySpec("CF8M", 1425, 165.0, 2.35, 4),
    "LM25": AlloySpec("LM25", 615, 90.0, 1.25, 2),
    "B148": AlloySpec("B148", 1040, 120.0, 1.60, 2),
}


def lookup(grade):
    """Return the spec for ``grade``. Grade codes are not case sensitive."""
    if not isinstance(grade, str):
        raise UnknownGrade(grade)
    key = grade.strip().upper()
    if key not in _BOOK:
        raise UnknownGrade(grade)
    return _BOOK[key]


def grades():
    """Every grade code in the book, sorted."""
    return sorted(_BOOK)


def is_light_alloy(spec):
    return spec.liquidus_c < 900
