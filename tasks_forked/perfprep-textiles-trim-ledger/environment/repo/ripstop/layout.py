"""Turning a scanned cut sheet into a bolt-by-bolt cutting plan."""

from dataclasses import dataclass

from . import grammar


class LayoutError(ValueError):
    """Raised when a sheet cannot be laid out on the bolt it was filed for."""


@dataclass(frozen=True)
class Strip:
    name: str
    per_row: int
    rows: int
    length_mm: int
    waste_mm: int


@dataclass(frozen=True)
class Plan:
    bolt_width_mm: int
    usable_mm: int
    strips: tuple
    total_length_mm: int
    waste_mm: int

    def strip(self, name):
        for strip in self.strips:
            if strip.name == name:
                return strip
        raise LayoutError("no strip named " + name)


def build_plan(sheet, bolt_width_mm):
    """Lay *sheet* across a bolt *bolt_width_mm* wide."""
    usable_mm = bolt_width_mm - 2 * sheet.selvage_mm
    if usable_mm <= 0:
        raise LayoutError("selvage leaves no usable width")

    strips = []
    total_length_mm = 0
    waste_mm = 0
    for piece in sheet.pieces:
        per_row = usable_mm // piece.width_mm
        if per_row <= 0:
            raise LayoutError(
                "piece %s is wider than the usable bolt" % piece.name
            )
        rows = -(-piece.qty // per_row)
        length_mm = rows * piece.length_mm
        strip_waste = rows * (usable_mm - per_row * piece.width_mm)
        strips.append(
            Strip(
                name=piece.name,
                per_row=per_row,
                rows=rows,
                length_mm=length_mm,
                waste_mm=strip_waste,
            )
        )
        total_length_mm += length_mm
        waste_mm += strip_waste

    return Plan(
        bolt_width_mm=bolt_width_mm,
        usable_mm=usable_mm,
        strips=tuple(strips),
        total_length_mm=total_length_mm,
        waste_mm=waste_mm,
    )


_PLAN_CACHE = {}


def plan_for(pattern):
    """The cutting plan filed against *pattern* at its current revision."""
    stamp = (pattern.key, pattern.revision)
    plan = _PLAN_CACHE.get(stamp)
    if plan is None:
        plan = build_plan(grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm)
        _PLAN_CACHE[stamp] = plan
    return plan


def forget(pattern_key=None):
    """Drop filed plans, either for one pattern key or for the whole shop."""
    if pattern_key is None:
        _PLAN_CACHE.clear()
        return
    for stamp in [s for s in _PLAN_CACHE if s[0] == pattern_key]:
        del _PLAN_CACHE[stamp]
