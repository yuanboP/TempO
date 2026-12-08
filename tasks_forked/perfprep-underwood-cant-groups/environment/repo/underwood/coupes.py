from dataclasses import dataclass


@dataclass(frozen=True)
class Coupe:
    """A cutting lot offered on a sale."""

    tag: str
    scribe: str
    cords: int
    season: str
