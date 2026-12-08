"""Brand irons, positions, and earmarks as recorded in a range book."""

from dataclasses import dataclass

POSITIONS = ("LH", "RH", "LS", "RS", "LR", "RR")
EAR_SIDES = ("L", "R")
EAR_STYLES = ("crop", "split", "underbit", "overbit", "swallowfork")


@dataclass(frozen=True)
class EarMark:
    ear: str
    style: str

    def __post_init__(self):
        if self.ear not in EAR_SIDES:
            raise ValueError("unknown ear side")
        if self.style not in EAR_STYLES:
            raise ValueError("unknown ear style")


@dataclass(frozen=True)
class BrandSpec:
    code: str
    iron: str
    position: str
    earmarks: tuple
    owner: str
    ranch: str

    def __post_init__(self):
        if not self.code or not _legal_code(self.code):
            raise ValueError("illegal brand code")
        if not self.iron:
            raise ValueError("iron drawing is required")
        if self.position not in POSITIONS:
            raise ValueError("unknown brand position")
        if not self.owner:
            raise ValueError("owner is required")
        object.__setattr__(self, "earmarks", tuple(self.earmarks))
        for mark in self.earmarks:
            if not isinstance(mark, EarMark):
                raise TypeError("earmarks must be EarMark values")


def _legal_code(code):
    if len(code) > 8:
        return False
    return all(ch.isalnum() for ch in code)
