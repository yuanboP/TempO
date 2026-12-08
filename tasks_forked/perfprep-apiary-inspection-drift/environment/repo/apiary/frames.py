"""Frame records as they are written down during a hive inspection."""

from dataclasses import dataclass
from typing import NamedTuple, Optional

COMB_KINDS = ("foundation", "drawn", "brood", "honey")


@dataclass(frozen=True)
class Frame:
    """One frame sitting in one slot of one hive body."""

    tag: str
    slot: int
    comb: str = "foundation"
    weight_g: int = 0

    def __post_init__(self):
        if self.comb not in COMB_KINDS:
            raise ValueError("unknown comb kind: %r" % (self.comb,))
        if self.slot < 0:
            raise ValueError("slot must not be negative")


class DriftEntry(NamedTuple):
    """Where a tagged frame sat last time versus where it sits now."""

    tag: str
    from_slot: Optional[int]
    to_slot: int
    comb_changed: bool


def sort_by_slot(frames):
    return sorted(frames, key=lambda f: f.slot)


def tags_of(frames):
    return [f.tag for f in frames]
