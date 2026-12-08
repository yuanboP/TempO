"""Line-oriented grade recipes.

A recipe is a sequence of `key: value` lines. Unknown keys are rejected.
Fiber lines may repeat. Accept lines are glob-style mill tokens.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from furnish.exceptions import RecipeError


@dataclass
class RecipeSpec:
    fibers: list[tuple[str, float]] = field(default_factory=list)
    freeness: float = 350.0
    kappa: float = 28.0
    moisture_max: float = 20.0
    accepts: list[str] = field(default_factory=list)


def parse_recipe(text: str) -> RecipeSpec:
    spec = RecipeSpec()
    if text is None:
        raise RecipeError("recipe is empty")
    body = text.strip()
    if not body:
        raise RecipeError("recipe is empty")
    for raw in body.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            raise RecipeError("expected key: value, got %r" % raw)
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if not value:
            raise RecipeError("missing value for %s" % key)
        _apply_line(spec, key, value)
    if not spec.fibers:
        raise RecipeError("recipe needs at least one fiber line")
    total = sum(frac for _, frac in spec.fibers)
    if abs(total - 1.0) > 0.02:
        raise RecipeError("fiber fractions must sum to 1.0, got %.3f" % total)
    if not spec.accepts:
        spec.accepts.append("*")
    return spec


def _apply_line(spec: RecipeSpec, key: str, value: str) -> None:
    if key in ("fiber", "furnish"):
        parts = value.split()
        if len(parts) != 2:
            raise RecipeError("fiber line wants `<name> <fraction>`")
        try:
            frac = float(parts[1])
        except ValueError as exc:
            raise RecipeError("fiber fraction is not a number") from exc
        if frac <= 0:
            raise RecipeError("fiber fraction must be positive")
        spec.fibers.append((parts[0].lower(), frac))
        return
    if key in ("freeness", "csf"):
        spec.freeness = _number(key, value)
        return
    if key == "kappa":
        spec.kappa = _number(key, value)
        return
    if key in ("moisture-max", "moisture_max", "max-moisture"):
        spec.moisture_max = _number(key, value)
        return
    if key in ("accept", "mill"):
        spec.accepts.append(value.lower())
        return
    if key == "name":
        return
    raise RecipeError("unknown recipe key %r" % key)


def _number(key: str, value: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise RecipeError("%s is not a number" % key) from exc
