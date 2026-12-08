from dataclasses import dataclass


@dataclass(frozen=True)
class LaySpec:
    """One row of a mill lay table, covering a tex window for a fibre."""

    fiber: str
    tex_lo: int
    tex_hi: int
    twists_per_m: float
    strand_count: int
    pitch_mm: float
    wax: str

    def __post_init__(self):
        fiber = str(self.fiber).strip().lower()
        if not fiber:
            raise ValueError("fiber is required")
        tex_lo = int(self.tex_lo)
        tex_hi = int(self.tex_hi)
        if tex_lo <= 0 or tex_hi < tex_lo:
            raise ValueError("tex window must be a positive interval")
        twists = float(self.twists_per_m)
        if twists <= 0:
            raise ValueError("twists_per_m must be positive")
        strands = int(self.strand_count)
        if strands < 2:
            raise ValueError("strand_count must be at least 2")
        pitch = float(self.pitch_mm)
        if pitch <= 0:
            raise ValueError("pitch_mm must be positive")
        wax = str(self.wax).strip().lower()
        if not wax:
            raise ValueError("wax is required")
        object.__setattr__(self, "fiber", fiber)
        object.__setattr__(self, "tex_lo", tex_lo)
        object.__setattr__(self, "tex_hi", tex_hi)
        object.__setattr__(self, "twists_per_m", twists)
        object.__setattr__(self, "strand_count", strands)
        object.__setattr__(self, "pitch_mm", pitch)
        object.__setattr__(self, "wax", wax)


class LayTable:
    """The mill's bound lay table. The jack reads it from a pressed card."""

    def __init__(self, specs):
        rows = tuple(specs)
        if not rows:
            raise ValueError("lay table is empty")
        _assert_disjoint(rows)
        self._specs = rows


def _assert_disjoint(rows):
    by_fiber = {}
    for spec in rows:
        by_fiber.setdefault(spec.fiber, []).append(spec)
    for fiber, group in by_fiber.items():
        ordered = sorted(group, key=lambda s: (s.tex_lo, s.tex_hi))
        for prev, cur in zip(ordered, ordered[1:]):
            if prev.tex_hi >= cur.tex_lo:
                raise ValueError(f"overlapping tex window for {fiber}")
