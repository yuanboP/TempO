"""A few named yards used by the tests and the keeper's desk."""

from __future__ import annotations

from .culverts import Culvert
from .paddles import Paddle
from .yard import Yard


def _lay(name: str, layout: list[tuple[str, int, list[tuple[str, str, int]]]]) -> Yard:
    paddles: list[Paddle] = []
    for culvert_name, reach, rails in layout:
        culvert = Culvert(culvert_name, reach)
        for key, scribe, span in rails:
            paddles.append(Paddle(key, scribe, culvert, span))
    return Yard(name, paddles)


def west_marsh() -> Yard:
    return _lay(
        "west-marsh",
        [
            ("north-barrel", 4, [("p0", "S00", 1), ("p1", "S01", 2)]),
            ("mid-barrel", 6, [("p2", "S02", 1), ("p3", "S03", 3)]),
            ("south-barrel", 5, [("p4", "S04", 2), ("p5", "S05", 1)]),
        ],
    )


def east_spit() -> Yard:
    return _lay(
        "east-spit",
        [
            ("flood-gate", 3, [("e0", "EA", 1), ("e1", "EB", 1), ("e2", "EC", 2)]),
            ("ebb-gate", 7, [("e3", "ED", 2), ("e4", "EE", 1)]),
        ],
    )


def pocket_creek() -> Yard:
    return _lay(
        "pocket-creek",
        [
            ("lone-barrel", 2, [("k0", "PK", 1)]),
        ],
    )


def stretch_yard(culverts: int = 8, per: int = 4) -> Yard:
    layout = []
    n = 0
    for i in range(culverts):
        rails = []
        for j in range(per):
            rails.append((f"p{n}", f"S{n:02d}", (j % 3) + 1))
            n += 1
        layout.append((f"c{i}", i + 2, rails))
    return _lay("stretch", layout)
