from dataclasses import dataclass


@dataclass(frozen=True)
class Cask:
    kind: str
    bilge: int
    inner_diameter: int
    stave_thickness: int
    stave_count: int


@dataclass(frozen=True)
class Groove:
    radius: int
    depth: int
    chime_inset: int
    stave_count: int
    kerf: int
