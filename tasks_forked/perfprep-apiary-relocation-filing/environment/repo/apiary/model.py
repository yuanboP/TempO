"""The things a co-operative keeps books on."""

from dataclasses import dataclass, field


@dataclass
class Yard:
    code: str
    name: str
    parish: str
    enrolled: bool = False


@dataclass
class Hive:
    tag: str
    yard_code: str
    queen_year: int
    frames: int = 10


@dataclass
class Inspection:
    ref: str
    hive_tag: str
    looked_on: str
    brood_frames: int
    varroa_drop: int
    receipt: str = None


@dataclass
class Treatment:
    ref: str
    hive_tag: str
    applied_on: str
    substance: str
    grams: int
    receipt: str = None


@dataclass
class Harvest:
    ref: str
    hive_tag: str
    taken_on: str
    supers: int
    kilos: float
    receipt: str = None


@dataclass
class Relocation:
    ref: str
    hive_tag: str
    from_yard: str
    to_yard: str
    moved_on: str
    hauler: str = "own vehicle"
    receipt: str = None


@dataclass
class Season:
    year: int
    yards: list = field(default_factory=list)

    def yard(self, code):
        for yard in self.yards:
            if yard.code == code:
                return yard
        raise KeyError(code)
