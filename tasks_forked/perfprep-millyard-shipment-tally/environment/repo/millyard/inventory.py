"""Boards and the bundles they arrive in."""

from dataclasses import dataclass
from typing import Tuple

SPECIES = ("oak", "ash", "pine", "poplar", "maple")
WANE = ("none", "light", "heavy")


@dataclass(frozen=True)
class Board:
    tag: str
    species: str
    moisture: int
    knots: int
    length_ft: int
    wane: str


@dataclass(frozen=True)
class Bundle:
    ticket: str
    boards: Tuple[Board, ...]

    def __len__(self):
        return len(self.boards)


def make_boards(count, seed=20240917):
    """A repeatable stack of boards, the way the yard's sample data reads."""
    boards = []
    state = seed
    for i in range(count):
        state = (state * 1103515245 + 12345) % (1 << 31)
        a = state >> 5
        state = (state * 1103515245 + 12345) % (1 << 31)
        b = state >> 5
        boards.append(
            Board(
                tag="B%04d" % i,
                species=SPECIES[a % len(SPECIES)],
                moisture=8 + (a // 7) % 27,
                knots=(b // 3) % 10,
                length_ft=6 + (b // 11) % 11,
                wane=WANE[(a + b) % len(WANE)],
            )
        )
    return boards


def make_bundle(ticket, count, seed=20240917):
    return Bundle(ticket=ticket, boards=tuple(make_boards(count, seed)))
