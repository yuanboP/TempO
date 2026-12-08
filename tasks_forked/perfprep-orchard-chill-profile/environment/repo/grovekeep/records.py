"""Value types shared by the grove modules."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Variety:
    """A catalogue entry for one fruit variety."""

    code: str
    name: str
    chill_hours: int
    pollen_group: str


@dataclass
class Block:
    """A planted block in the district register."""

    block_id: str
    variety: str
    rows: int
    rootstock: str
