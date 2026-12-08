"""Press bodies on the floor and the ink units they carry."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Press:
    name: str
    units: Tuple[str, ...]
    sheet_mm: Tuple[int, int]
    max_forms: int


PRESSES = {
    "roland-704": Press("roland-704", ("K", "C", "M", "Y"), (720, 1020), 32),
    "heidel-xl8": Press(
        "heidel-xl8", ("K", "C", "M", "Y", "S1", "S2"), (1050, 1420), 48
    ),
}


def press(name):
    """Look a press up by its floor code."""
    return PRESSES[name]
