from dataclasses import dataclass, fields


@dataclass(frozen=True)
class Passage:
    """One vessel moving through a chamber."""

    vessel: str
    pool: str
    flag: str
    draught: float
    wait_min: int
    cargo_t: float

    @staticmethod
    def numeric_names():
        return ("draught", "wait_min", "cargo_t")

    @staticmethod
    def grouping_names():
        return ("pool", "flag")

    @staticmethod
    def field_names():
        return tuple(f.name for f in fields(Passage))
