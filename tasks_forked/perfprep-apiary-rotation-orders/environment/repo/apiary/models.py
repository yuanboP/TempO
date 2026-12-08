"""Record types used across the yard."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Frame:
    """A single mounted comb frame."""

    tag: str
    position: int
    comb_age: int = 0
    brood_cells: int = 0
    honey_cells: int = 0


@dataclass
class Hive:
    """A hive body holding frames in slot order."""

    code: str
    frames: List[Frame] = field(default_factory=list)

    def slot_count(self):
        return len(self.frames)


@dataclass(frozen=True)
class ChecklistItem:
    """One line of an inspection checklist."""

    tag: str
    looking_for: str = "brood"


@dataclass(frozen=True)
class InspectionNote:
    tag: str
    outcome: str
    detail: str


@dataclass(frozen=True)
class HarvestRow:
    tag: str
    honey_cells: int
    drawn: bool


@dataclass(frozen=True)
class RotationRequest:
    """A request to see a tagged frame sitting in a particular slot."""

    tag: str
    target_position: int
    reason: str = "routine"


@dataclass(frozen=True)
class MoveOrder:
    tag: str
    status: str
    target_position: int
    from_position: Optional[int]
    comb_age: Optional[int]
    reason: str


@dataclass
class RotationPlan:
    orders: List[MoveOrder]
    moved: int
    untouched: int
