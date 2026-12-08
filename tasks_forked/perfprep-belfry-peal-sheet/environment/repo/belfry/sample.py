from __future__ import annotations

from typing import List

from belfry.parish import ParishBook
from belfry.tower import Tower
from belfry.types import Bell


CATALOGUE: List[Bell] = [
    Bell("Gabriel", "F#5", 4, "free", False, "front", "right"),
    Bell("Cuthbert", "E5", 5, "free", False, "front", "right"),
    Bell("Bede", "D5", 5, "seized", False, "front", "left"),
    Bell("Hilda", "C#5", 6, "free", False, "front", "right"),
    Bell("Aidan", "B4", 7, "muffled", False, "front", "left"),
    Bell("Oswald", "A4", 8, "free", True, "front", "right"),
    Bell("Cuthburga", "G#4", 9, "free", False, "front", "left"),
    Bell("Wilfrid", "F#4", 11, "free", False, "back", "right"),
    Bell("Chad", "E4", 13, "free", False, "back", "left"),
    Bell("Dunstan", "D4", 16, "seized", True, "back", "right"),
    Bell("Etheldreda", "C#4", 18, "free", False, "back", "left"),
    Bell("Swithun", "B3", 21, "free", False, "back", "right"),
    Bell("Botolph", "A3", 24, "muffled", False, "back", "left"),
    Bell("Frideswide", "G#3", 28, "free", False, "back", "right"),
    Bell("Alphege", "F#3", 32, "free", False, "back", "left"),
    Bell("Wulstan", "E3", 32, "free", False, "back", "right"),
]


def sample_parish() -> ParishBook:
    return ParishBook(CATALOGUE)


def opened_tower() -> Tower:
    return Tower(sample_parish()).open_for_practice()
