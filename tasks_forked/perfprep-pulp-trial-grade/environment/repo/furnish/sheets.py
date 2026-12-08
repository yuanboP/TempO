"""Bind a recipe into a cook sheet and apply that sheet to a chip lot."""

from __future__ import annotations

import re
from dataclasses import dataclass

from furnish.exceptions import RecipeError
from furnish.lots import ChipLot, CookResult
from furnish.parse import parse_recipe
from furnish.tables import ALIASES, MILL_GRID, MOISTURE_KNOTS, SPECIES


@dataclass(frozen=True)
class BoundFiber:
    name: str
    fraction: float
    yield_base: float
    brightness_shift: float
    kappa_shift: float
    freeness_shift: float
    moisture_penalty: float


@dataclass(frozen=True)
class CookSheet:
    fibers: tuple[BoundFiber, ...]
    freeness: float
    kappa: float
    moisture_max: float
    mill_patterns: tuple[re.Pattern[str], ...]
    mill_additives: tuple[tuple[str, dict], ...]
    moisture_curve: tuple[tuple[float, float], ...]


def compile_sheet(text: str) -> CookSheet:
    spec = parse_recipe(text)
    fibers = tuple(_bind_fiber(name, frac) for name, frac in spec.fibers)
    patterns = tuple(_mill_pattern(token) for token in spec.accepts)
    additives = tuple(sorted(MILL_GRID.items()))
    curve = _bind_moisture_curve(fibers)
    return CookSheet(
        fibers=fibers,
        freeness=spec.freeness,
        kappa=spec.kappa,
        moisture_max=spec.moisture_max,
        mill_patterns=patterns,
        mill_additives=additives,
        moisture_curve=curve,
    )


def apply_sheet(sheet: CookSheet, lot: ChipLot) -> CookResult:
    if not _mill_accepted(sheet, lot.mill):
        return _reject(lot, "mill")
    if lot.moisture > sheet.moisture_max:
        return _reject(lot, "moisture")
    mix_total = sum(lot.species_mix.values())
    if mix_total <= 0:
        return _reject(lot, "empty-mix")
    yield_pct = 0.0
    brightness = lot.brightness
    kappa = lot.kappa
    freeness = sheet.freeness
    for fiber in sheet.fibers:
        share = fiber.fraction
        yield_pct += share * fiber.yield_base
        brightness += share * fiber.brightness_shift
        kappa += share * fiber.kappa_shift
        freeness += share * fiber.freeness_shift
    mill_key = lot.mill.split("-")[0].lower()
    additive = dict(sheet.mill_additives).get(mill_key, {})
    yield_pct += additive.get("yield", 0.0)
    brightness += additive.get("bright", 0.0)
    kappa += additive.get("kappa", 0.0)
    freeness += additive.get("free", 0.0)
    yield_pct -= _moisture_penalty(sheet, lot.moisture)
    overlap = _species_overlap(sheet, lot)
    yield_pct *= 0.85 + 0.15 * overlap
    return CookResult(
        lot_id=lot.lot_id,
        accepted=True,
        reason="",
        yield_pct=round(yield_pct, 4),
        brightness=round(brightness, 4),
        kappa=round(kappa, 4),
        freeness=round(freeness, 4),
    )


def cook_from_text(text: str, lot: ChipLot) -> CookResult:
    """Cook one lot from a recipe string."""
    return apply_sheet(compile_sheet(text), lot)


def _bind_fiber(name: str, fraction: float) -> BoundFiber:
    key = ALIASES.get(name.lower())
    if key is None or key not in SPECIES:
        raise RecipeError("unknown fiber %r" % name)
    yield_base, bright, kappa, freeness, penalty = SPECIES[key]
    return BoundFiber(
        name=key,
        fraction=fraction,
        yield_base=yield_base,
        brightness_shift=bright,
        kappa_shift=kappa,
        freeness_shift=freeness,
        moisture_penalty=penalty,
    )


def _mill_pattern(token: str) -> re.Pattern[str]:
    escaped = []
    for ch in token:
        if ch == "*":
            escaped.append(".*")
        elif ch == "?":
            escaped.append(".")
        else:
            escaped.append(re.escape(ch))
    return re.compile("^" + "".join(escaped) + "$")


def _bind_moisture_curve(fibers: tuple[BoundFiber, ...]) -> tuple[tuple[float, float], ...]:
    weight = sum(f.fraction * f.moisture_penalty for f in fibers)
    knots = []
    for moist in MOISTURE_KNOTS:
        # Quadratic lift above 12% moisture, scaled by the bound fibers.
        over = max(0.0, moist - 12.0)
        knots.append((moist, weight * over * over * 0.012))
    return tuple(knots)


def _moisture_penalty(sheet: CookSheet, moisture: float) -> float:
    curve = sheet.moisture_curve
    if not curve:
        return 0.0
    if moisture <= curve[0][0]:
        return curve[0][1]
    if moisture >= curve[-1][0]:
        return curve[-1][1]
    for i in range(1, len(curve)):
        x0, y0 = curve[i - 1]
        x1, y1 = curve[i]
        if moisture <= x1:
            t = (moisture - x0) / (x1 - x0) if x1 != x0 else 0.0
            return y0 + t * (y1 - y0)
    return curve[-1][1]


def _mill_accepted(sheet: CookSheet, mill: str) -> bool:
    token = mill.lower()
    return any(pat.match(token) for pat in sheet.mill_patterns)


def _species_overlap(sheet: CookSheet, lot: ChipLot) -> float:
    wanted = {f.name: f.fraction for f in sheet.fibers}
    have = {}
    for raw, frac in lot.species_mix.items():
        key = ALIASES.get(raw.lower(), raw.lower())
        have[key] = have.get(key, 0.0) + frac
    total = sum(have.values()) or 1.0
    shared = 0.0
    for name, frac in wanted.items():
        shared += min(frac, have.get(name, 0.0) / total)
    return max(0.0, min(1.0, shared))


def _reject(lot: ChipLot, reason: str) -> CookResult:
    return CookResult(
        lot_id=lot.lot_id,
        accepted=False,
        reason=reason,
        yield_pct=0.0,
        brightness=0.0,
        kappa=0.0,
        freeness=0.0,
    )
